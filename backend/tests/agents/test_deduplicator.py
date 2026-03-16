"""
Unit tests for DeduplicatorAgent (Task 2.6).
Tests deduplication with mocked Bedrock embeddings and ChromaDB.
"""

import pytest
import asyncio
from unittest.mock import MagicMock, patch

from app.agents.deduplicator import (
    DeduplicatorAgent, DeduplicatorInput, DeduplicatorOutput,
    haversine_distance,
)
from tests.conftest import make_embed_response


class TestHaversineDistance:
    """Test the Haversine distance utility."""

    def test_same_point_is_zero(self):
        d = haversine_distance(40.7128, -74.0060, 40.7128, -74.0060)
        assert d == 0.0

    def test_nearby_points(self):
        """Two points ~100m apart should return ~100m."""
        d = haversine_distance(40.7128, -74.0060, 40.7137, -74.0060)
        assert 80 < d < 120

    def test_far_points(self):
        """NYC to LA should be > 3000 km."""
        d = haversine_distance(40.7128, -74.0060, 34.0522, -118.2437)
        assert d > 3_000_000


class TestDeduplicatorAgent:
    """Test suite for the Deduplicator Agent."""

    def _make_agent(self, mock_embedding=[0.1] * 128, query_results=None):
        """Create a deduplicator with mocked Bedrock and ChromaDB."""
        bedrock = MagicMock()
        bedrock.invoke_model.return_value = make_embed_response(mock_embedding)

        collection = MagicMock()
        if query_results is None:
            # No existing issues
            collection.query.return_value = {"ids": [[]], "distances": [[]], "metadatas": [[]]}
        else:
            collection.query.return_value = query_results

        return DeduplicatorAgent(bedrock, collection), collection

    def test_no_existing_issues_not_duplicate(self):
        """Should NOT flag as duplicate when no similar issues exist."""
        agent, _ = self._make_agent()

        result = asyncio.get_event_loop().run_until_complete(
            agent.check_duplicate(DeduplicatorInput(
                description="Large pothole on Main Street",
                location=(40.7128, -74.0060),
                category="roads",
                issue_id="issue-1",
                ticket_number="CP-TEST-001",
            ))
        )

        assert result.is_duplicate is False
        assert result.duplicate_of_id is None
        assert result.processing_time >= 0

    def test_similar_and_nearby_is_duplicate(self):
        """Should flag as duplicate when similar text + nearby location."""
        query_results = {
            "ids": [["existing-issue-1"]],
            "distances": [[0.05]],  # cosine distance; similarity = 0.95
            "metadatas": [[{
                "issue_id": "existing-issue-1",
                "ticket_number": "CP-OLD-001",
                "category": "roads",
                "latitude": 40.7128,
                "longitude": -74.0060,
            }]],
        }
        agent, _ = self._make_agent(query_results=query_results)

        result = asyncio.get_event_loop().run_until_complete(
            agent.check_duplicate(DeduplicatorInput(
                description="Another pothole on Main Street",
                location=(40.7129, -74.0061),  # Very close
                category="roads",
                issue_id="issue-2",
                ticket_number="CP-TEST-002",
            ))
        )

        assert result.is_duplicate is True
        assert result.duplicate_of_id == "existing-issue-1"
        assert result.similarity_score >= 0.85

    def test_similar_but_far_away_not_duplicate(self):
        """Should NOT flag as duplicate when text is similar but locations are far apart."""
        query_results = {
            "ids": [["far-issue"]],
            "distances": [[0.05]],  # Very similar text
            "metadatas": [[{
                "issue_id": "far-issue",
                "ticket_number": "CP-FAR-001",
                "category": "roads",
                "latitude": 34.0522,  # LA
                "longitude": -118.2437,
            }]],
        }
        agent, _ = self._make_agent(query_results=query_results)

        result = asyncio.get_event_loop().run_until_complete(
            agent.check_duplicate(DeduplicatorInput(
                description="Pothole on Main Street",
                location=(40.7128, -74.0060),  # NYC
                category="roads",
                issue_id="issue-3",
                ticket_number="CP-TEST-003",
            ))
        )

        assert result.is_duplicate is False

    def test_low_similarity_not_duplicate(self):
        """Should NOT flag as duplicate when similarity is below threshold."""
        query_results = {
            "ids": [["other-issue"]],
            "distances": [[0.5]],  # similarity = 0.5, below 0.85
            "metadatas": [[{
                "issue_id": "other-issue",
                "ticket_number": "CP-OTHER-001",
                "category": "roads",
                "latitude": 40.7128,
                "longitude": -74.0060,
            }]],
        }
        agent, _ = self._make_agent(query_results=query_results)

        result = asyncio.get_event_loop().run_until_complete(
            agent.check_duplicate(DeduplicatorInput(
                description="Completely different issue",
                location=(40.7128, -74.0060),
                category="roads",
                issue_id="issue-4",
                ticket_number="CP-TEST-004",
            ))
        )

        assert result.is_duplicate is False

    def test_embedding_stored_in_chromadb(self):
        """Should store the new issue embedding in ChromaDB after checking."""
        agent, collection = self._make_agent()

        asyncio.get_event_loop().run_until_complete(
            agent.check_duplicate(DeduplicatorInput(
                description="New issue description",
                location=(40.7128, -74.0060),
                category="parks",
                issue_id="store-test-id",
                ticket_number="CP-STORE-001",
            ))
        )

        collection.add.assert_called_once()
        call_kwargs = collection.add.call_args.kwargs
        assert call_kwargs["ids"] == ["store-test-id"]
        assert call_kwargs["metadatas"][0]["category"] == "parks"

    def test_bedrock_embedding_called(self):
        """Should invoke Bedrock to generate embedding."""
        bedrock = MagicMock()
        bedrock.invoke_model.return_value = make_embed_response([0.1] * 128)
        collection = MagicMock()
        collection.query.return_value = {"ids": [[]], "distances": [[]], "metadatas": [[]]}

        agent = DeduplicatorAgent(bedrock, collection)

        asyncio.get_event_loop().run_until_complete(
            agent.check_duplicate(DeduplicatorInput(
                description="Test embedding call",
                issue_id="embed-test",
                ticket_number="CP-EMBED-001",
            ))
        )

        bedrock.invoke_model.assert_called_once()
