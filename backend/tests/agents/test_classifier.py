"""
Unit tests for ClassifierAgent (Task 2.3).
Tests classification with mocked Bedrock responses.
"""

import pytest
import asyncio
from unittest.mock import MagicMock

from app.agents.classifier import ClassifierAgent, ClassifierInput, VALID_CATEGORIES
from tests.conftest import make_bedrock_response


class TestClassifierAgent:
    """Test suite for the Classifier Agent."""

    def _make_agent(self, mock_response: dict):
        client = MagicMock()
        client.invoke_model.return_value = make_bedrock_response(mock_response)
        return ClassifierAgent(client)

    def test_classify_road_issue(self):
        """Should classify a pothole report as 'roads' category."""
        agent = self._make_agent({
            "category": "roads",
            "sub_category": "pothole",
            "confidence": 0.95,
            "reasoning": "Report describes a large pothole on a road."
        })

        result = asyncio.get_event_loop().run_until_complete(
            agent.classify(ClassifierInput(
                description="Large pothole on Main Street near the intersection.",
                ticket_number="CP-TEST-001",
            ))
        )

        assert result.category == "roads"
        assert result.sub_category == "pothole"
        assert result.confidence == 0.95
        assert result.processing_time >= 0
        assert len(result.reasoning) > 0

    def test_classify_water_issue(self):
        """Should classify a water leak as 'water' category."""
        agent = self._make_agent({
            "category": "water",
            "sub_category": "leak",
            "confidence": 0.92,
            "reasoning": "Report describes water leak from a fire hydrant."
        })

        result = asyncio.get_event_loop().run_until_complete(
            agent.classify(ClassifierInput(
                description="Water leaking from fire hydrant on Park Blvd.",
                ticket_number="CP-TEST-002",
            ))
        )

        assert result.category == "water"
        assert result.sub_category == "leak"
        assert 0.0 <= result.confidence <= 1.0

    def test_classify_lighting_issue(self):
        """Should classify a street light issue as 'lighting'."""
        agent = self._make_agent({
            "category": "lighting",
            "sub_category": "outage",
            "confidence": 0.88,
            "reasoning": "Broken street light."
        })

        result = asyncio.get_event_loop().run_until_complete(
            agent.classify(ClassifierInput(
                description="Street light is out on Elm Drive.",
                ticket_number="CP-TEST-003",
            ))
        )

        assert result.category == "lighting"
        assert result.category in VALID_CATEGORIES

    def test_invalid_category_defaults_to_other(self):
        """Should default to 'other' when LLM returns an invalid category."""
        agent = self._make_agent({
            "category": "invalid_category_xyz",
            "sub_category": "unknown",
            "confidence": 0.5,
            "reasoning": "Not sure."
        })

        result = asyncio.get_event_loop().run_until_complete(
            agent.classify(ClassifierInput(
                description="Something strange.",
                ticket_number="CP-TEST-004",
            ))
        )

        assert result.category == "other"

    def test_confidence_clamping(self):
        """Should clamp confidence to [0.0, 1.0] range."""
        agent = self._make_agent({
            "category": "roads",
            "sub_category": "crack",
            "confidence": 1.5,  # Out of range
            "reasoning": "Very confident."
        })

        result = asyncio.get_event_loop().run_until_complete(
            agent.classify(ClassifierInput(description="Cracked road.", ticket_number="CP-TEST-005"))
        )

        assert result.confidence == 1.0

    def test_negative_confidence_clamped(self):
        """Should clamp negative confidence to 0.0."""
        agent = self._make_agent({
            "category": "parks",
            "sub_category": "damage",
            "confidence": -0.5,
            "reasoning": "Not sure."
        })

        result = asyncio.get_event_loop().run_until_complete(
            agent.classify(ClassifierInput(description="Broken bench.", ticket_number="CP-TEST-006"))
        )

        assert result.confidence == 0.0

    def test_all_valid_categories(self):
        """Confirm all valid categories are accepted."""
        for cat in VALID_CATEGORIES:
            agent = self._make_agent({
                "category": cat,
                "sub_category": "test",
                "confidence": 0.9,
                "reasoning": "Test."
            })

            result = asyncio.get_event_loop().run_until_complete(
                agent.classify(ClassifierInput(description=f"Test {cat}", ticket_number=f"CP-{cat}"))
            )

            assert result.category == cat

    def test_bedrock_api_called_correctly(self):
        """Should invoke Bedrock with correct model ID and message format."""
        client = MagicMock()
        client.invoke_model.return_value = make_bedrock_response({
            "category": "roads", "sub_category": "pothole",
            "confidence": 0.9, "reasoning": "test"
        })
        agent = ClassifierAgent(client)

        asyncio.get_event_loop().run_until_complete(
            agent.classify(ClassifierInput(description="Pothole", ticket_number="CP-API-TEST"))
        )

        client.invoke_model.assert_called_once()
        call_kwargs = client.invoke_model.call_args
        assert call_kwargs.kwargs["modelId"] == "amazon.nova-lite-v1:0"

    def test_classify_raises_on_bedrock_error(self):
        """Should raise when Bedrock API fails."""
        client = MagicMock()
        client.invoke_model.side_effect = Exception("Bedrock unavailable")
        agent = ClassifierAgent(client)

        with pytest.raises(Exception, match="Bedrock unavailable"):
            asyncio.get_event_loop().run_until_complete(
                agent.classify(ClassifierInput(description="Test", ticket_number="CP-ERR"))
            )
