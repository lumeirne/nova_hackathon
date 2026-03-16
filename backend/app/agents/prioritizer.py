"""
Prioritizer Agent — Assigns a priority score (1-10) based on multiple factors
using Amazon Nova 2 Lite.
"""

import json
import time
import logging
from dataclasses import dataclass, field
from typing import Dict, Tuple

logger = logging.getLogger(__name__)

PRIORITIZATION_PROMPT = """You are a municipal issue prioritization specialist for CityPulse.

Evaluate the following urban issue report and assign a priority score from 1 (lowest) to 10 (highest).

Consider these factors:
1. **Safety Risk** (weight: 30%) - Could someone be injured? Is there immediate danger?
2. **Population Impact** (weight: 25%) - How many people are affected?
3. **Infrastructure Criticality** (weight: 20%) - Is critical infrastructure at stake?
4. **Report Frequency** (weight: 15%) - How many people have reported this? (currently {report_count} reports)
5. **Time Sensitivity** (weight: 10%) - Will the issue worsen over time?

ISSUE DETAILS:
- Category: {category}
- Sub-category: {sub_category}
- Description: {description}
- Location: ({latitude}, {longitude})
- Number of reports: {report_count}

Respond ONLY with valid JSON in this exact format:
{{
  "priority_score": <integer 1-10>,
  "reasoning": "<brief explanation>",
  "factors": {{
    "safety_risk": <float 0-10>,
    "population_impact": <float 0-10>,
    "infrastructure_criticality": <float 0-10>,
    "report_frequency": <float 0-10>,
    "time_sensitivity": <float 0-10>
  }}
}}
"""


@dataclass
class PrioritizerInput:
    description: str
    category: str = ""
    sub_category: str = ""
    location: Tuple[float, float] = (0.0, 0.0)
    report_count: int = 1
    ticket_number: str = ""


@dataclass
class PrioritizerOutput:
    priority_score: int = 5
    reasoning: str = ""
    factors: Dict[str, float] = field(default_factory=dict)
    processing_time: float = 0.0


class PrioritizerAgent:
    """Assigns priority scores to urban issues using Amazon Nova 2 Lite."""

    def __init__(self, bedrock_client):
        self.model_id = "amazon.nova-lite-v1:0"
        self.client = bedrock_client

    async def prioritize(self, input_data: PrioritizerInput) -> PrioritizerOutput:
        start = time.time()

        logger.info(f"Prioritizer starting for ticket {input_data.ticket_number}, report_count={input_data.report_count}")
        prompt = PRIORITIZATION_PROMPT.format(
            description=input_data.description,
            category=input_data.category,
            sub_category=input_data.sub_category,
            latitude=input_data.location[0],
            longitude=input_data.location[1],
            report_count=input_data.report_count,
        )

        logger.info(f"Prioritizer invoking model {self.model_id} for ticket {input_data.ticket_number}")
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
                        "maxTokens": 500,
                        "temperature": 0.1,
                    },
                }),
            )

            response_body = json.loads(response["body"].read())
            output_text = response_body["output"]["message"]["content"][0]["text"]
            logger.debug(f"Prioritizer model response received for ticket {input_data.ticket_number}")
            result = json.loads(output_text.strip())

            score = int(result.get("priority_score", 5))
            score = min(max(score, 1), 10)
            logger.info(f"Prioritizer result for ticket {input_data.ticket_number}: priority={score}/10, factors={result.get('factors', {})}")

            return PrioritizerOutput(
                priority_score=score,
                reasoning=result.get("reasoning", ""),
                factors=result.get("factors", {}),
                processing_time=time.time() - start,
            )

        except Exception as e:
            logger.error(f"Prioritization failed for {input_data.ticket_number}: {e}")
            raise
