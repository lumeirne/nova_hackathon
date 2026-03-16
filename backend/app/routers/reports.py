"""
Report submission endpoints — POST /api/reports and POST /api/chat
"""

import json
import uuid
import asyncio
import logging
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session

from app.database import get_db
from app.config import UPLOADS_DIR, MAX_IMAGES_PER_REPORT, MAX_UPLOAD_SIZE_MB, ALLOWED_IMAGE_TYPES
from app.models.database_models import Issue, IssueUpdate, ChatMessage
from app.models.schemas import ReportSubmitResponse, ChatRequest, ChatResponse
from app.agents.pipeline import AgentPipeline

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["reports"])


def _generate_ticket_number(db: Session) -> str:
    """Generate the next yearly ticket number from persisted data.

    Using DB state avoids duplicates when the backend process restarts.
    """
    year = datetime.now().year
    prefix = f"CP-{year}-"

    latest = (
        db.query(Issue.ticket_number)
        .filter(Issue.ticket_number.like(f"{prefix}%"))
        .order_by(Issue.ticket_number.desc())
        .first()
    )

    if latest and latest[0]:
        try:
            last_seq = int(str(latest[0]).split("-")[-1])
        except (ValueError, IndexError):
            last_seq = 0
    else:
        last_seq = 0

    return f"{prefix}{last_seq + 1:04d}"


async def _run_pipeline(issue_id: str, db: Session):
    """Background task: run the AI agent pipeline."""
    try:
        logger.info("Pipeline task started for issue_id=%s", issue_id)
        pipeline = AgentPipeline(db)
        result = await pipeline.process_issue(issue_id)
        if result.success:
            logger.info(
                "Pipeline completed for issue_id=%s in %.2fs",
                issue_id,
                result.total_time,
            )
        else:
            logger.error("Pipeline failed for issue_id=%s: %s", issue_id, result.error)
    except Exception as e:
        logger.error("Pipeline background task error for issue_id=%s: %s", issue_id, e, exc_info=True)


@router.post("/reports", response_model=ReportSubmitResponse)
async def submit_report(
    background_tasks: BackgroundTasks,
    description: str = Form(...),
    latitude: float = Form(...),
    longitude: float = Form(...),
    address: Optional[str] = Form(None),
    reporter_name: Optional[str] = Form(None),
    reporter_email: Optional[str] = Form(None),
    reporter_phone: Optional[str] = Form(None),
    images: list[UploadFile] = File(default=[]),
    db: Session = Depends(get_db),
):
    """Submit a new issue report with optional images and contact info."""
    logger.info(
        "Incoming report submission: has_contact=%s image_count=%d",
        bool(reporter_name or reporter_email or reporter_phone),
        len(images),
    )

    # Validate images
    if len(images) > MAX_IMAGES_PER_REPORT:
        raise HTTPException(400, f"Maximum {MAX_IMAGES_PER_REPORT} images allowed.")

    # Save uploaded images
    saved_images = []
    for img in images:
        if img.content_type not in ALLOWED_IMAGE_TYPES:
            raise HTTPException(400, f"Invalid image type: {img.content_type}")

        content = await img.read()
        if len(content) > MAX_UPLOAD_SIZE_MB * 1024 * 1024:
            raise HTTPException(400, f"Image exceeds {MAX_UPLOAD_SIZE_MB}MB limit.")

        filename = f"{uuid.uuid4()}_{img.filename}"
        filepath = UPLOADS_DIR / filename
        with open(filepath, "wb") as f:
            f.write(content)
        saved_images.append(str(filepath))

    if saved_images:
        logger.info("Saved %d image(s) for new report", len(saved_images))

    # Generate ticket and create issue
    ticket_number = _generate_ticket_number(db)
    title = description[:100] + ("..." if len(description) > 100 else "")

    issue = Issue(
        ticket_number=ticket_number,
        title=title,
        description=description,
        latitude=latitude,
        longitude=longitude,
        address=address,
        reporter_name=reporter_name,
        reporter_email=reporter_email,
        reporter_phone=reporter_phone,
        images=json.dumps(saved_images),
        status="open",
        processing_status="pending",
    )
    db.add(issue)
    db.flush()
    logger.info("Issue created: issue_id=%s ticket=%s", issue.id, ticket_number)

    # Activity log
    update = IssueUpdate(
        issue_id=issue.id,
        action="created",
        details="Issue report submitted by citizen.",
        performed_by="citizen",
    )
    db.add(update)
    db.commit()
    logger.info("Issue persisted and initial activity log stored: issue_id=%s", issue.id)

    # Trigger pipeline in background
    background_tasks.add_task(_run_pipeline, issue.id, db)
    logger.info("Pipeline background task queued: issue_id=%s", issue.id)

    return ReportSubmitResponse(
        ticket_number=ticket_number,
        status="processing",
        estimated_processing_time=10.0,
    )


# ─────────────────── Chat Interface ───────────────────

CHAT_STEPS = ["description", "images", "location", "contact", "submit"]

CHAT_PROMPTS = {
    "description": "Hello! I'm CityPulse, your urban issue reporting assistant. 🏙️\n\nPlease describe the issue you'd like to report. Be as detailed as possible — what's the problem, where exactly is it, and how severe does it seem?",
    "images": "Thank you for the description! 📸\n\nWould you like to attach any photos of the issue? You can drag-and-drop images or skip this step by typing 'skip'.",
    "location": "Great! Now I need the location. 📍\n\nYou can either:\n1. Allow location access for GPS coordinates\n2. Type an address\n3. Place a pin on the map\n\nPlease provide the location of the issue.",
    "contact": "Almost done! 📋\n\nWould you like to leave your contact information (name, email, phone) for follow-ups? Type 'skip' to submit anonymously.",
    "submit": "Thank you! I have all the information I need. Let me submit your report... ⏳",
}


@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """Conversational reporting interface — guides user through issue submission."""
    session_id = request.session_id
    logger.info("Chat message received: session_id=%s", session_id)

    # Get conversation history
    history = (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at)
        .all()
    )

    # Save user message
    user_msg = ChatMessage(
        session_id=session_id,
        role="user",
        content=request.message,
        context=json.dumps(request.context) if request.context else None,
    )
    db.add(user_msg)
    db.commit()

    # Determine current step
    user_messages = [m for m in history if m.role == "user"]
    step_index = len(user_messages)  # 0-indexed: 0=desc, 1=images, 2=location, 3=contact

    collected_data = {}

    if step_index == 0:
        # Received description
        collected_data["description"] = request.message
        next_step = "images"
        reply = CHAT_PROMPTS["images"]

    elif step_index == 1:
        # Images step
        if request.context and request.context.get("images"):
            collected_data["images"] = request.context["images"]
        next_step = "location"
        reply = CHAT_PROMPTS["location"]

    elif step_index == 2:
        # Location step
        if request.context and request.context.get("location"):
            collected_data["location"] = request.context["location"]
        else:
            collected_data["location"] = {"address": request.message}
        next_step = "contact"
        reply = CHAT_PROMPTS["contact"]

    elif step_index == 3:
        # Contact step
        if request.message.lower().strip() != "skip":
            collected_data["contact_info"] = {"name": request.message}
        next_step = "submit"

        # Gather all conversation data and submit
        all_data = _gather_session_data(history, request)
        ticket = await _submit_from_chat(all_data, background_tasks, db)
        logger.info("Chat flow submitted report: session_id=%s ticket=%s", session_id, ticket)
        reply = f"✅ Your report has been submitted successfully!\n\n🎫 **Ticket Number: {ticket}**\n\nOur AI agents are now classifying, prioritizing, and routing your issue. You'll receive updates soon. Thank you for helping make our city better!"

    else:
        next_step = "description"
        reply = CHAT_PROMPTS["description"]

    # Save assistant message
    bot_msg = ChatMessage(
        session_id=session_id,
        role="assistant",
        content=reply,
    )
    db.add(bot_msg)
    db.commit()

    return ChatResponse(
        reply=reply,
        next_step=next_step,
        collected_data=collected_data,
    )


def _gather_session_data(history, current_request):
    """Reconstruct all data from the conversation."""
    data = {"description": "", "images": [], "location": None, "contact_info": {}}
    user_msgs = [m for m in history if m.role == "user"]

    if len(user_msgs) >= 1:
        data["description"] = user_msgs[0].content

    if len(user_msgs) >= 2:
        ctx_str = user_msgs[1].context
        if ctx_str:
            ctx = json.loads(ctx_str)
            data["images"] = ctx.get("images", [])

    if len(user_msgs) >= 3:
        ctx_str = user_msgs[2].context
        if ctx_str:
            ctx = json.loads(ctx_str)
            data["location"] = ctx.get("location")
        if not data["location"]:
            data["location"] = {"address": user_msgs[2].content}

    # Current contact info
    if current_request.message.lower().strip() != "skip":
        data["contact_info"]["name"] = current_request.message

    return data


async def _submit_from_chat(data: dict, background_tasks: BackgroundTasks, db: Session) -> str:
    """Create an issue from gathered chat data."""
    ticket_number = _generate_ticket_number(db)
    desc = data.get("description", "No description provided")
    title = desc[:100] + ("..." if len(desc) > 100 else "")
    loc = data.get("location") or {}

    issue = Issue(
        ticket_number=ticket_number,
        title=title,
        description=desc,
        latitude=loc.get("lat", 0.0),
        longitude=loc.get("lng", 0.0),
        address=loc.get("address"),
        reporter_name=data.get("contact_info", {}).get("name"),
        reporter_email=data.get("contact_info", {}).get("email"),
        reporter_phone=data.get("contact_info", {}).get("phone"),
        images=json.dumps(data.get("images", [])),
        status="open",
        processing_status="pending",
    )
    db.add(issue)
    db.flush()
    logger.info("Issue created from chat: issue_id=%s ticket=%s", issue.id, ticket_number)

    update = IssueUpdate(
        issue_id=issue.id,
        action="created",
        details="Issue submitted via chat interface.",
        performed_by="citizen",
    )
    db.add(update)
    db.commit()

    background_tasks.add_task(_run_pipeline, issue.id, db)
    logger.info("Pipeline background task queued from chat: issue_id=%s", issue.id)
    return ticket_number
