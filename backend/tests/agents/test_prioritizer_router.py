"""
Unit tests for PrioritizerAgent and RouterAgent (Task 2.10).
Tests prioritization scoring and department routing with mocked Bedrock.
"""

import pytest
import asyncio
from unittest.mock import MagicMock

from app.agents.prioritizer import PrioritizerAgent, PrioritizerInput
from app.agents.router import RouterAgent, RouterInput, CATEGORY_DEPARTMENT_MAP
from tests.conftest import make_bedrock_response


class TestPrioritizerAgent:
    """Test suite for the Prioritizer Agent."""

    def _make_agent(self, mock_response: dict):
        client = MagicMock()
        client.invoke_model.return_value = make_bedrock_response(mock_response)
        return PrioritizerAgent(client)

    def test_high_priority_safety_issue(self):
        """Should assign high priority to safety-critical issues."""
        agent = self._make_agent({
            "priority_score": 9,
            "reasoning": "Open sinkhole poses immediate danger to pedestrians.",
            "factors": {
                "safety_risk": 10.0,
                "population_impact": 8.0,
                "infrastructure_criticality": 7.0,
                "report_frequency": 3.0,
                "time_sensitivity": 9.0,
            }
        })

        result = asyncio.get_event_loop().run_until_complete(
            agent.prioritize(PrioritizerInput(
                description="Open sinkhole in the middle of pedestrian walkway.",
                category="roads",
                sub_category="sinkhole",
                report_count=5,
                ticket_number="CP-PRI-001",
            ))
        )

        assert result.priority_score == 9
        assert result.processing_time >= 0
        assert "sinkhole" in result.reasoning.lower() or len(result.reasoning) > 0
        assert "safety_risk" in result.factors

    def test_low_priority_cosmetic_issue(self):
        """Should assign low priority to cosmetic issues."""
        agent = self._make_agent({
            "priority_score": 2,
            "reasoning": "Minor graffiti with no safety concern.",
            "factors": {
                "safety_risk": 0.5,
                "population_impact": 1.0,
                "infrastructure_criticality": 0.5,
                "report_frequency": 1.0,
                "time_sensitivity": 1.0,
            }
        })

        result = asyncio.get_event_loop().run_until_complete(
            agent.prioritize(PrioritizerInput(
                description="Small graffiti tag on back of bus stop.",
                category="other",
                sub_category="graffiti",
                report_count=1,
                ticket_number="CP-PRI-002",
            ))
        )

        assert result.priority_score == 2
        assert result.priority_score >= 1
        assert result.priority_score <= 10

    def test_priority_clamped_to_range(self):
        """Should clamp priority to [1, 10] if LLM returns out-of-range value."""
        agent = self._make_agent({
            "priority_score": 15,
            "reasoning": "Very critical.",
            "factors": {}
        })

        result = asyncio.get_event_loop().run_until_complete(
            agent.prioritize(PrioritizerInput(description="Test", ticket_number="CP-PRI-003"))
        )

        assert result.priority_score == 10

    def test_priority_clamped_lower_bound(self):
        """Should clamp zero priority to 1."""
        agent = self._make_agent({
            "priority_score": 0,
            "reasoning": "Not critical.",
            "factors": {}
        })

        result = asyncio.get_event_loop().run_until_complete(
            agent.prioritize(PrioritizerInput(description="Test", ticket_number="CP-PRI-004"))
        )

        assert result.priority_score == 1

    def test_medium_priority_with_multiple_reports(self):
        """Multiple reports should contribute to higher factors."""
        agent = self._make_agent({
            "priority_score": 7,
            "reasoning": "Multiple reports of the same broken light.",
            "factors": {
                "safety_risk": 5.0,
                "population_impact": 6.0,
                "infrastructure_criticality": 5.0,
                "report_frequency": 8.0,
                "time_sensitivity": 5.0,
            }
        })

        result = asyncio.get_event_loop().run_until_complete(
            agent.prioritize(PrioritizerInput(
                description="Street light out on busy road.",
                category="lighting",
                sub_category="outage",
                report_count=8,
                ticket_number="CP-PRI-005",
            ))
        )

        assert result.priority_score == 7
        assert result.factors.get("report_frequency", 0) > 5

    def test_raises_on_bedrock_error(self):
        """Should raise when Bedrock fails."""
        client = MagicMock()
        client.invoke_model.side_effect = RuntimeError("Service unavailable")
        agent = PrioritizerAgent(client)

        with pytest.raises(RuntimeError, match="Service unavailable"):
            asyncio.get_event_loop().run_until_complete(
                agent.prioritize(PrioritizerInput(description="Test", ticket_number="CP-ERR"))
            )


class TestRouterAgent:
    """Test suite for the Router Agent."""

    def _make_agent(self, mock_response: dict, db_session):
        client = MagicMock()
        client.invoke_model.return_value = make_bedrock_response(mock_response)
        return RouterAgent(client, db_session)

    def test_route_to_roads_department(self, seeded_db, db_session):
        """Should route a roads issue to Roads & Transportation."""
        agent = self._make_agent(
            {"department_name": "Roads & Transportation", "reasoning": "Pothole is a roads issue."}, db_session
        )

        result = asyncio.get_event_loop().run_until_complete(
            agent.route(RouterInput(
                category="roads",
                sub_category="pothole",
                priority_score=8,
                description="Large pothole on Main Street.",
                ticket_number="CP-RT-001",
            ))
        )

        assert result.department_name == "Roads & Transportation"
        assert result.department_id != ""
        assert result.sla_deadline is not None

    def test_sla_critical_priority(self, seeded_db, db_session):
        """Priority 8-10 should get 24-hour SLA."""
        agent = self._make_agent(
            {"department_name": "Water & Sewage", "reasoning": "Water issue."}, db_session
        )

        result = asyncio.get_event_loop().run_until_complete(
            agent.route(RouterInput(
                category="water", sub_category="leak",
                priority_score=9, description="Major water leak.",
                ticket_number="CP-RT-002",
            ))
        )

        from datetime import datetime, timezone, timedelta
        now = datetime.now(timezone.utc)
        expected_max = now + timedelta(hours=25)
        assert result.sla_deadline <= expected_max

    def test_sla_medium_priority(self, seeded_db, db_session):
        """Priority 5-7 should get 72-hour SLA."""
        agent = self._make_agent(
            {"department_name": "Street Lighting", "reasoning": "Lighting issue."}, db_session
        )

        result = asyncio.get_event_loop().run_until_complete(
            agent.route(RouterInput(
                category="lighting", sub_category="outage",
                priority_score=6, description="Light out.",
                ticket_number="CP-RT-003",
            ))
        )

        from datetime import datetime, timezone, timedelta
        now = datetime.now(timezone.utc)
        expected_max = now + timedelta(hours=73)
        assert result.sla_deadline <= expected_max

    def test_sla_low_priority(self, seeded_db, db_session):
        """Priority 1-4 should get 7-day SLA."""
        agent = self._make_agent(
            {"department_name": "General Services", "reasoning": "Low priority."}, db_session
        )

        result = asyncio.get_event_loop().run_until_complete(
            agent.route(RouterInput(
                category="other", sub_category="graffiti",
                priority_score=3, description="Small graffiti.",
                ticket_number="CP-RT-004",
            ))
        )

        from datetime import datetime, timezone, timedelta
        now = datetime.now(timezone.utc)
        expected_max = now + timedelta(days=7, hours=1)
        assert result.sla_deadline <= expected_max

    def test_fallback_routing_on_llm_error(self, seeded_db, db_session):
        """Should use category map fallback when LLM fails."""
        client = MagicMock()
        client.invoke_model.side_effect = Exception("LLM Error")
        agent = RouterAgent(client, db_session)

        result = asyncio.get_event_loop().run_until_complete(
            agent.route(RouterInput(
                category="sanitation", sub_category="garbage",
                priority_score=5, description="Garbage overflow.",
                ticket_number="CP-RT-005",
            ))
        )

        assert result.department_name == "Sanitation & Waste"
        assert "Fallback" in result.routing_reasoning or "fallback" in result.routing_reasoning.lower()

    def test_category_department_map_completeness(self):
        """All valid categories must have a department mapping."""
        from app.agents.classifier import VALID_CATEGORIES
        for cat in VALID_CATEGORIES:
            assert cat in CATEGORY_DEPARTMENT_MAP, f"Missing mapping for category: {cat}"
