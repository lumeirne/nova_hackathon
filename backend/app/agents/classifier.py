"""
Classifier Agent — Uses Amazon Nova 2 Lite to classify urban issues.

Assigns:
  - category (roads, water, lighting, sanitation, parks, traffic, buildings, other)
  - sub_category
  - confidence score
"""

import json
import time
import base64
import logging
from dataclasses import dataclass, field
from typing import List, Optional
from pathlib import Path

logger = logging.getLogger(__name__)

VALID_CATEGORIES = [
    "roads", "water", "lighting", "sanitation",
    "parks", "traffic", "buildings", "other",
]

CLASSIFICATION_PROMPT = """You are an urban issue classifier for a municipal government system called CityPulse.

Analyze the following citizen report and classify it into exactly ONE category and a sub-category.

CATEGORIES (choose exactly one):
- roads: potholes, sidewalk damage, pavement cracks, road signs, road markings
- water: leaks, flooding, drainage, water supply, sewage, fire hydrants
- lighting: street light outages, damaged fixtures, electrical hazards
- sanitation: garbage overflow, illegal dumping, waste collection, recycling
- parks: playground safety, equipment damage, tree hazards, park maintenance
- traffic: signal malfunction, congestion, accidents, signs, road closures
- buildings: structural damage, unsafe buildings, construction complaints
- other: vandalism, graffiti, noise, any issue not covered above

CITIZEN REPORT:
{description}

Respond ONLY with valid JSON in this exact format:
{{
  "category": "<one of the categories above>",
  "sub_category": "<specific sub-type within the category>",
  "confidence": <float between 0.0 and 1.0>,
  "reasoning": "<brief explanation for your classification>"
}}
"""


@dataclass
class ClassifierInput:
    description: str
    images: List[str] = field(default_factory=list)  # File paths or base64
    ticket_number: str = ""


@dataclass
class ClassifierOutput:
    category: str
    sub_category: str
    confidence: float
    reasoning: str
    processing_time: float = 0.0


class ClassifierAgent:
    """Classifies urban issues using Amazon Nova 2 Lite via Bedrock."""

    def __init__(self, bedrock_client):
        self.model_id = "amazon.nova-lite-v1:0"
        self.client = bedrock_client

    async def classify(self, input_data: ClassifierInput) -> ClassifierOutput:
        start = time.time()

        # Build message content
        content = []

        # Add images if present
        for img_path in input_data.images:
            try:
                img_content = self._load_image(img_path)
                if img_content:
                    content.append(img_content)
            except Exception as e:
                logger.warning(f"Could not load image {img_path}: {e}")

        if input_data.images:
            logger.info(f"Classifier loaded {len(input_data.images)} image(s) for ticket {input_data.ticket_number}")

        # Add text prompt
        prompt = CLASSIFICATION_PROMPT.format(description=input_data.description)
        content.append({"text": prompt})

        # Invoke model
        logger.info(f"Classifier invoking model {self.model_id} for ticket {input_data.ticket_number}")
        try:
            response = self.client.invoke_model(
                modelId=self.model_id,
                contentType="application/json",
                accept="application/json",
                body=json.dumps({
                    "messages": [
                        {"role": "user", "content": content}
                    ],
                    "inferenceConfig": {
                        "maxTokens": 500,
                        "temperature": 0.1,
                    },
                }),
            )

            response_body = json.loads(response["body"].read())
            output_text = response_body["output"]["message"]["content"][0]["text"]
            logger.debug(f"Classifier model response received for ticket {input_data.ticket_number}")

            # Parse JSON from response
            result = json.loads(output_text.strip())
            logger.info(f"Classifier parsed response for ticket {input_data.ticket_number}: {result.get('category')}/{result.get('sub_category')}")

            category = result.get("category", "other").lower()
            if category not in VALID_CATEGORIES:
                logger.warning(f"Classifier invalid category '{category}' for ticket {input_data.ticket_number}, defaulting to 'other'")
                category = "other"

            logger.info(f"Classifier completed for ticket {input_data.ticket_number} (confidence: {result.get('confidence', 0.8):.2f})")
            return ClassifierOutput(
                category=category,
                sub_category=result.get("sub_category", "general"),
                confidence=min(max(float(result.get("confidence", 0.8)), 0.0), 1.0),
                reasoning=result.get("reasoning", ""),
                processing_time=time.time() - start,
            )

        except Exception as e:
            logger.error(f"Classification failed for {input_data.ticket_number}: {e}")
            fallback = self._fallback_classify(input_data.description)
            logger.warning(
                "Using local fallback classifier for ticket %s -> %s/%s",
                input_data.ticket_number,
                fallback.category,
                fallback.sub_category,
            )
            fallback.processing_time = time.time() - start
            return fallback

    def _fallback_classify(self, description: str) -> ClassifierOutput:
        """Simple keyword fallback used when Bedrock is unavailable."""
        text = (description or "").lower()

        rules = [
            ("roads", "pothole", ["pothole", "road crack", "pavement", "asphalt", "sidewalk"]),
            ("water", "leak", ["leak", "flood", "drain", "sewage", "hydrant", "water main"]),
            ("lighting", "street_light_outage", ["street light", "streetlight", "light outage", "lamp post", "dark street"]),
            ("sanitation", "waste_overflow", ["garbage", "trash", "dumping", "waste", "recycling", "bin overflow"]),
            ("parks", "park_maintenance", ["park", "playground", "tree hazard", "swing", "bench"]),
            ("traffic", "signal_malfunction", ["traffic light", "signal", "intersection", "congestion", "road closure", "stop sign"]),
            ("buildings", "structural_damage", ["building", "construction", "unsafe structure", "crack in wall", "collapse"]),
        ]

        for category, sub_category, keywords in rules:
            if any(keyword in text for keyword in keywords):
                return ClassifierOutput(
                    category=category,
                    sub_category=sub_category,
                    confidence=0.62,
                    reasoning="Assigned by local keyword fallback because AI model was unavailable.",
                )

        return ClassifierOutput(
            category="other",
            sub_category="general",
            confidence=0.4,
            reasoning="No strong keyword match in local fallback classifier.",
        )

    def _load_image(self, image_path: str) -> Optional[dict]:
        """Load an image and return it as a Bedrock-compatible content block."""
        path = Path(image_path)
        if not path.exists():
            return None

        suffix = path.suffix.lower()
        media_type_map = {
            ".jpg": "jpeg", ".jpeg": "jpeg",
            ".png": "png", ".webp": "webp", ".gif": "gif",
        }
        fmt = media_type_map.get(suffix, "jpeg")

        with open(path, "rb") as f:
            data = base64.b64encode(f.read()).decode("utf-8")

        return {
            "image": {
                "format": fmt,
                "source": {"bytes": data},
            }
        }
