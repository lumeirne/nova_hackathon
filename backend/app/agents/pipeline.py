"""
Agent Pipeline Orchestrator — Executes the 4 agents in sequence with retry logic.

Order: Classifier → Deduplicator → Prioritizer → Router
"""

import asyncio
import json
import time
import logging
from dataclasses import dataclass, field
from typing import Optional, Dict, Any

import boto3
import chromadb

from app.config import (
    AWS_REGION, AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY,
    CHROMA_PERSIST_DIR, MAX_AGENT_RETRIES,
    NOVA_LITE_MODEL_ID, NOVA_EMBED_MODEL_ID,
)
from app.agents.classifier import ClassifierAgent, ClassifierInput
from app.agents.deduplicator import DeduplicatorAgent, DeduplicatorInput
from app.agents.prioritizer import PrioritizerAgent, PrioritizerInput
from app.agents.router import RouterAgent, RouterInput

logger = logging.getLogger(__name__)


@dataclass
class ProcessingResult:
    success: bool = False
    error: Optional[str] = None
    total_time: float = 0.0
    classifier_output: Any = None
    dedup_output: Any = None
    priority_output: Any = None
    router_output: Any = None
    agent_times: Dict[str, float] = field(default_factory=dict)


class AgentPipeline:
    """Orchestrates the 4-agent processing pipeline."""

    def __init__(self, db_session):
        self.db = db_session
        self.max_retries = MAX_AGENT_RETRIES

        # Initialize Bedrock client
        bedrock_kwargs = {
            "service_name": "bedrock-runtime",
            "region_name": AWS_REGION,
        }
        if AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY:
            bedrock_kwargs["aws_access_key_id"] = AWS_ACCESS_KEY_ID
            bedrock_kwargs["aws_secret_access_key"] = AWS_SECRET_ACCESS_KEY

        self.bedrock_client = boto3.client(**bedrock_kwargs)

        # Initialize ChromaDB
        self.chroma_client = chromadb.PersistentClient(path=CHROMA_PERSIST_DIR)
        self.chroma_collection = self.chroma_client.get_or_create_collection(
            name="issues",
            metadata={"hnsw:space": "cosine"},
        )

        # Initialize agents
        self.classifier = ClassifierAgent(self.bedrock_client)
        self.deduplicator = DeduplicatorAgent(self.bedrock_client, self.chroma_collection)
        self.prioritizer = PrioritizerAgent(self.bedrock_client)
        self.router = RouterAgent(self.bedrock_client, self.db)

    async def process_issue(self, issue_id: str) -> ProcessingResult:
        """Run the full 4-agent pipeline on an issue."""
        from app.models.database_models import Issue, IssueUpdate

        start_time = time.time()
        agent_times = {}

        logger.info("Pipeline started: issue_id=%s", issue_id)

        issue = self.db.query(Issue).filter(Issue.id == issue_id).first()
        if not issue:
            logger.warning("Pipeline aborted: issue not found issue_id=%s", issue_id)
            return ProcessingResult(
                success=False,
                error=f"Issue {issue_id} not found",
                total_time=time.time() - start_time,
            )

        # Mark as processing
        issue.processing_status = "processing"
        self.db.commit()
        logger.info("Issue marked processing: issue_id=%s ticket=%s", issue.id, issue.ticket_number)

        images = json.loads(issue.images) if issue.images else []

        try:
            # ── Stage 1: Classification ──
            logger.info("Stage 1/4 classification started: issue_id=%s", issue.id)
            classifier_input = ClassifierInput(
                description=issue.description,
                images=images,
                ticket_number=issue.ticket_number,
            )
            classifier_output = await self._retry_agent(
                self.classifier.classify, classifier_input
            )
            agent_times["classifier"] = classifier_output.processing_time
            logger.info(
                "Stage 1/4 classification completed: issue_id=%s category=%s/%s confidence=%.2f duration=%.2fs",
                issue.id,
                classifier_output.category,
                classifier_output.sub_category,
                classifier_output.confidence,
                classifier_output.processing_time,
            )

            # Update issue with classification
            issue.category = classifier_output.category
            issue.sub_category = classifier_output.sub_category
            issue.ai_confidence = classifier_output.confidence
            issue.ai_reasoning = classifier_output.reasoning
            self.db.commit()

            self._log_update(issue.id, "classified", 
                f"Category: {classifier_output.category}/{classifier_output.sub_category} "
                f"(confidence: {classifier_output.confidence:.2f})"
            )

            # ── Stage 2: Deduplication ──
            logger.info("Stage 2/4 deduplication started: issue_id=%s", issue.id)
            dedup_input = DeduplicatorInput(
                description=issue.description,
                images=images,
                location=(issue.latitude or 0, issue.longitude or 0),
                category=classifier_output.category,
                ticket_number=issue.ticket_number,
                issue_id=issue.id,
            )
            dedup_output = await self._retry_agent(
                self.deduplicator.check_duplicate, dedup_input
            )
            agent_times["deduplicator"] = dedup_output.processing_time
            logger.info(
                "Stage 2/4 deduplication completed: issue_id=%s is_duplicate=%s similarity=%.2f duration=%.2fs",
                issue.id,
                dedup_output.is_duplicate,
                dedup_output.similarity_score,
                dedup_output.processing_time,
            )

            # Update issue with dedup info
            issue.is_duplicate = dedup_output.is_duplicate
            issue.duplicate_of_id = dedup_output.duplicate_of_id
            issue.cluster_id = dedup_output.cluster_id
            issue.similarity_score = dedup_output.similarity_score
            self.db.commit()

            if dedup_output.is_duplicate:
                # Increment report count on the original
                original = self.db.query(Issue).filter(
                    Issue.id == dedup_output.duplicate_of_id
                ).first()
                if original:
                    original.report_count = (original.report_count or 1) + 1
                    self.db.commit()

                self._log_update(issue.id, "duplicate_detected",
                    f"Duplicate of {dedup_output.duplicate_of_id} "
                    f"(similarity: {dedup_output.similarity_score:.2f})"
                )

            # ── Stage 3: Prioritization ──
            logger.info("Stage 3/4 prioritization started: issue_id=%s", issue.id)
            report_count = 1
            if dedup_output.is_duplicate and dedup_output.duplicate_of_id:
                original = self.db.query(Issue).filter(
                    Issue.id == dedup_output.duplicate_of_id
                ).first()
                report_count = original.report_count if original else 1

            prioritizer_input = PrioritizerInput(
                description=issue.description,
                category=classifier_output.category,
                sub_category=classifier_output.sub_category,
                location=(issue.latitude or 0, issue.longitude or 0),
                report_count=report_count,
                ticket_number=issue.ticket_number,
            )
            priority_output = await self._retry_agent(
                self.prioritizer.prioritize, prioritizer_input
            )
            agent_times["prioritizer"] = priority_output.processing_time
            logger.info(
                "Stage 3/4 prioritization completed: issue_id=%s priority=%s duration=%.2fs",
                issue.id,
                priority_output.priority_score,
                priority_output.processing_time,
            )

            # Update issue with priority
            issue.priority = priority_output.priority_score
            issue.priority_reasoning = priority_output.reasoning
            issue.priority_factors = json.dumps(priority_output.factors)
            self.db.commit()

            self._log_update(issue.id, "prioritized",
                f"Priority: {priority_output.priority_score}/10"
            )

            # ── Stage 4: Routing ──
            logger.info("Stage 4/4 routing started: issue_id=%s", issue.id)
            router_input = RouterInput(
                category=classifier_output.category,
                sub_category=classifier_output.sub_category,
                priority_score=priority_output.priority_score,
                description=issue.description,
                ticket_number=issue.ticket_number,
            )
            router_output = await self._retry_agent(
                self.router.route, router_input
            )
            agent_times["router"] = router_output.processing_time
            logger.info(
                "Stage 4/4 routing completed: issue_id=%s department=%s duration=%.2fs",
                issue.id,
                router_output.department_name,
                router_output.processing_time,
            )

            # Update issue with routing
            issue.department_id = router_output.department_id
            issue.sla_deadline = router_output.sla_deadline
            issue.routing_reasoning = router_output.routing_reasoning
            issue.processing_status = "completed"
            issue.processing_time = time.time() - start_time
            self.db.commit()

            self._log_update(issue.id, "routed",
                f"Routed to {router_output.department_name}, "
                f"SLA: {router_output.sla_deadline.isoformat() if router_output.sla_deadline else 'N/A'}"
            )

            logger.info(
                "Pipeline completed successfully: issue_id=%s total_duration=%.2fs",
                issue.id,
                time.time() - start_time,
            )

            return ProcessingResult(
                success=True,
                total_time=time.time() - start_time,
                classifier_output=classifier_output,
                dedup_output=dedup_output,
                priority_output=priority_output,
                router_output=router_output,
                agent_times=agent_times,
            )

        except Exception as e:
            issue.processing_status = "error"
            issue.processing_error = str(e)
            self.db.commit()

            self._log_update(issue.id, "processing_error", str(e))

            logger.error(f"Pipeline failed for issue {issue_id}: {e}", exc_info=True)
            return ProcessingResult(
                success=False,
                error=str(e),
                total_time=time.time() - start_time,
                agent_times=agent_times,
            )

    async def _retry_agent(self, agent_func, *args, **kwargs):
        """Execute an agent function with retry and exponential backoff."""
        last_error = None
        for attempt in range(self.max_retries):
            try:
                return await agent_func(*args, **kwargs)
            except Exception as e:
                last_error = e
                if attempt < self.max_retries - 1:
                    wait_time = 2 ** attempt
                    logger.warning(
                        f"Agent {agent_func.__qualname__} failed (attempt {attempt + 1}/{self.max_retries}). "
                        f"Retrying in {wait_time}s: {e}"
                    )
                    await asyncio.sleep(wait_time)
        raise last_error

    def _log_update(self, issue_id: str, action: str, details: str):
        """Create an activity log entry."""
        from app.models.database_models import IssueUpdate
        update = IssueUpdate(
            issue_id=issue_id,
            action=action,
            details=details,
            performed_by="ai_pipeline",
        )
        self.db.add(update)
        self.db.commit()
