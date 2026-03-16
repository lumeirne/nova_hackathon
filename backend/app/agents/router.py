"""
Router Agent — Assigns issues to departments and sets SLA deadlines
using Amazon Nova 2 Lite.

SLA rules (from design spec):
  Priority 8-10 → 24 hours
  Priority 5-7  → 72 hours
  Priority 1-4  → 7 days
"""

import json
import time
import logging
from dataclasses import dataclass
from datetime import datetime, timezone, timedelta

logger = logging.getLogger(__name__)

ROUTING_PROMPT = """You are a municipal issue routing specialist for CityPulse.

Given the following issue, select the most appropriate department to handle it.

AVAILABLE DEPARTMENTS:
{departments_list}

ISSUE DETAILS:
- Category: {category}
- Sub-Category: {sub_category}
- Priority: {priority_score}/10
- Description: {description}

Select the single best department. Respond ONLY with valid JSON:
{{
  "department_name": "<exact department name from the list>",
  "reasoning": "<brief explanation for the routing decision>"
}}
"""


@dataclass
class RouterInput:
    category: str
    sub_category: str
    priority_score: int
    description: str
    ticket_number: str = ""


@dataclass
class RouterOutput:
    department_id: str = ""
    department_name: str = ""
    sla_deadline: datetime = None
    routing_reasoning: str = ""
    processing_time: float = 0.0


# Category → Department name mapping (fallback)
CATEGORY_DEPARTMENT_MAP = {
    "roads": "Roads & Transportation",
    "water": "Water & Sewage",
    "lighting": "Street Lighting",
    "sanitation": "Sanitation & Waste",
    "parks": "Parks & Recreation",
    "traffic": "Traffic Management",
    "buildings": "Building & Structures",
    "other": "General Services",
}


class RouterAgent:
    """Routes issues to departments and sets SLA deadlines."""

    def __init__(self, bedrock_client, db_session):
        self.model_id = "amazon.nova-lite-v1:0"
        self.client = bedrock_client
        self.db = db_session

    async def route(self, input_data: RouterInput) -> RouterOutput:
        start = time.time()

        logger.info(f"Router starting for ticket {input_data.ticket_number}, priority={input_data.priority_score}/10")
        # Load departments from DB
        from app.models.database_models import Department
        departments = self.db.query(Department).all()
        logger.debug(f"Router loaded {len(departments)} departments from database")
        dept_lookup = {d.name: d for d in departments}
        dept_list_str = "\n".join(
            f"- {d.name}: {d.description}" for d in departments
        )

        prompt = ROUTING_PROMPT.format(
            departments_list=dept_list_str,
            category=input_data.category,
            sub_category=input_data.sub_category,
            priority_score=input_data.priority_score,
            description=input_data.description,
        )

        logger.info(f"Router invoking model {self.model_id} for ticket {input_data.ticket_number}")
        try:
            response = self.client.invoke_model(
                modelId=self.model_id,
                contentType="application/json",
                accept="application/json",
                body=json.dumps({
                    "messages": [
                        {"role": "user", "content": [{"text": prompt}]}
                    ],
                    "inferenceConfig": {
                        "maxTokens": 300,
                        "temperature": 0.1,
                    },
                }),
            )

            response_body = json.loads(response["body"].read())
            output_text = response_body["output"]["message"]["content"][0]["text"]
            logger.debug(f"Router model response received for ticket {input_data.ticket_number}")
            result = json.loads(output_text.strip())

            dept_name = result.get("department_name", "")
            reasoning = result.get("reasoning", "")
            logger.info(f"Router LLM decision for ticket {input_data.ticket_number}: department='{dept_name}'")

        except Exception as e:
            logger.warning(f"Router LLM routing failed for ticket {input_data.ticket_number}, using fallback: {e}")
            dept_name = CATEGORY_DEPARTMENT_MAP.get(input_data.category, "General Services")
            reasoning = f"Fallback routing based on category '{input_data.category}'"
            logger.info(f"Router fallback for ticket {input_data.ticket_number}: department='{dept_name}'")

        # Resolve department
        dept = dept_lookup.get(dept_name)
        if not dept:
            logger.warning(f"Router department '{dept_name}' not found in database for ticket {input_data.ticket_number}, attempting fallback")
            # Fallback to category map
            fallback_name = CATEGORY_DEPARTMENT_MAP.get(input_data.category, "General Services")
            dept = dept_lookup.get(fallback_name)
            if not dept:
                dept = departments[0] if departments else None
                logger.warning(f"Router using first available department for ticket {input_data.ticket_number}")

        # Calculate SLA deadline
        sla_deadline = self._calculate_sla(input_data.priority_score)
        logger.info(f"Router SLA deadline for ticket {input_data.ticket_number}: {sla_deadline.isoformat() if sla_deadline else 'N/A'} (priority={input_data.priority_score})")

        logger.info(f"Router completed for ticket {input_data.ticket_number}: assigned to {dept.name if dept else 'Unknown'}")
        return RouterOutput(
            department_id=dept.id if dept else "",
            department_name=dept.name if dept else "Unknown",
            sla_deadline=sla_deadline,
            routing_reasoning=reasoning,
            processing_time=time.time() - start,
        )

    @staticmethod
    def _calculate_sla(priority_score: int) -> datetime:
        now = datetime.now(timezone.utc)
        if priority_score >= 8:
            return now + timedelta(hours=24)
        elif priority_score >= 5:
            return now + timedelta(hours=72)
        else:
            return now + timedelta(days=7)
