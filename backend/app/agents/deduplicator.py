"""
Deduplicator Agent — Detects duplicate issue reports using
Amazon Nova Multimodal Embeddings + ChromaDB vector similarity + geographic proximity.
"""

import json
import time
import math
import logging
import base64
from dataclasses import dataclass, field
from typing import List, Optional, Tuple
from pathlib import Path

from app.config import SIMILARITY_THRESHOLD, DISTANCE_THRESHOLD_METERS

logger = logging.getLogger(__name__)


@dataclass
class DeduplicatorInput:
    description: str
    images: List[str] = field(default_factory=list)
    location: Tuple[float, float] = (0.0, 0.0)  # (lat, lng)
    category: str = ""
    ticket_number: str = ""
    issue_id: str = ""


@dataclass
class DeduplicatorOutput:
    is_duplicate: bool = False
    duplicate_of_id: Optional[str] = None
    similarity_score: float = 0.0
    distance_meters: Optional[float] = None
    cluster_id: str = ""
    processing_time: float = 0.0


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate the great-circle distance between two points in meters."""
    R = 6_371_000  # Earth radius in meters
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)

    a = (math.sin(d_phi / 2) ** 2 +
         math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c


class DeduplicatorAgent:
    """Detects duplicate issue reports using embeddings and geographic distance."""

    def __init__(self, bedrock_client, chroma_collection):
        self.embedding_model_id = "amazon.nova-embed-multimodal-v1:0"
        self.bedrock_client = bedrock_client
        self.collection = chroma_collection
        self.similarity_threshold = SIMILARITY_THRESHOLD
        self.distance_threshold = DISTANCE_THRESHOLD_METERS

    async def check_duplicate(self, input_data: DeduplicatorInput) -> DeduplicatorOutput:
        start = time.time()

        logger.info(f"Deduplicator starting for ticket {input_data.ticket_number}, category {input_data.category}")
        try:
            # 1. Generate embedding for the new issue
            logger.info(f"Deduplicator generating embedding using model {self.embedding_model_id} for ticket {input_data.ticket_number}")
            embedding = self._generate_embedding(input_data.description, input_data.images)
            logger.debug(f"Deduplicator embedding generated (dim: {len(embedding)}) for ticket {input_data.ticket_number}")

            # 2. Query ChromaDB for similar issues
            logger.info(f"Deduplicator querying ChromaDB (threshold={self.similarity_threshold:.2f}, distance={self.distance_threshold}m) for ticket {input_data.ticket_number}")
            results = self.collection.query(
                query_embeddings=[embedding],
                n_results=5,
                where={"category": input_data.category} if input_data.category else None,
            )
            logger.info(f"Deduplicator ChromaDB returned {len(results.get('ids', [[]])[0]) if results else 0} potential matches for ticket {input_data.ticket_number}")

            # 3. Check for duplicates
            is_duplicate = False
            duplicate_of_id = None
            best_similarity = 0.0
            best_distance = None

            if results and results["ids"] and results["ids"][0]:
                for i, doc_id in enumerate(results["ids"][0]):
                    similarity = 1 - results["distances"][0][i]  # ChromaDB returns distances
                    logger.debug(f"Deduplicator checking match {i+1}: similarity={similarity:.4f} vs threshold={self.similarity_threshold:.2f}")

                    if similarity >= self.similarity_threshold:
                        # Check geographic proximity
                        metadata = results["metadatas"][0][i]
                        doc_lat = metadata.get("latitude", 0)
                        doc_lng = metadata.get("longitude", 0)

                        distance = haversine_distance(
                            input_data.location[0], input_data.location[1],
                            doc_lat, doc_lng,
                        )
                        logger.debug(f"Deduplicator geo-proximity: distance={distance:.0f}m vs threshold={self.distance_threshold}m")

                        if distance <= self.distance_threshold:
                            if similarity > best_similarity:
                                is_duplicate = True
                                duplicate_of_id = metadata.get("issue_id", doc_id)
                                best_similarity = similarity
                                best_distance = distance
                                logger.warning(f"Deduplicator found duplicate: ORIGINAL_TICKET={metadata.get('ticket_number')} SIMILARITY={similarity:.4f} DISTANCE={distance:.0f}m")

            # 4. Store the new issue embedding in ChromaDB
            logger.info(f"Deduplicator storing embedding in ChromaDB for ticket {input_data.ticket_number}")
            self.collection.add(
                ids=[input_data.issue_id or input_data.ticket_number],
                embeddings=[embedding],
                metadatas=[{
                    "issue_id": input_data.issue_id,
                    "ticket_number": input_data.ticket_number,
                    "category": input_data.category,
                    "latitude": input_data.location[0],
                    "longitude": input_data.location[1],
                }],
                documents=[input_data.description],
            )

            if is_duplicate:
                logger.warning(f"Deduplicator result for ticket {input_data.ticket_number}: IS_DUPLICATE (of={duplicate_of_id}, similarity={best_similarity:.4f}, distance={best_distance:.0f}m)")
            else:
                logger.info(f"Deduplicator result for ticket {input_data.ticket_number}: UNIQUE (no duplicates found)")

            return DeduplicatorOutput(
                is_duplicate=is_duplicate,
                duplicate_of_id=duplicate_of_id,
                similarity_score=best_similarity,
                distance_meters=best_distance,
                cluster_id=duplicate_of_id or input_data.issue_id,
                processing_time=time.time() - start,
            )

        except Exception as e:
            logger.error(f"Deduplication failed for {input_data.ticket_number}: {e}")
            raise

    def _generate_embedding(self, text: str, images: List[str] = None) -> List[float]:
        """Generate embedding using Amazon Nova Multimodal Embeddings."""
        input_body = {"inputText": text}

        # Add first image if available
        if images:
            for img_path in images[:1]:  # Nova embed supports 1 image
                path = Path(img_path)
                if path.exists():
                    with open(path, "rb") as f:
                        img_b64 = base64.b64encode(f.read()).decode("utf-8")
                    input_body["inputImage"] = img_b64
                    break

        response = self.bedrock_client.invoke_model(
            modelId=self.embedding_model_id,
            contentType="application/json",
            accept="application/json",
            body=json.dumps(input_body),
        )

        response_body = json.loads(response["body"].read())
        return response_body["embedding"]
