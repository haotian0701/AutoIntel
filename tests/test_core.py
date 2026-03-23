"""Tests for CrossMarket Intelligence core components."""

from __future__ import annotations

import json

import pytest

from crossmarket_intel.config import AgentRole, MarketRegion, Settings
from crossmarket_intel.graph.state import CrossMarketState, _merge_region_findings
from crossmarket_intel.models.schemas import (
    EntityMapping,
    Finding,
    RegionFindings,
    ResearchPlan,
    ResearchSubTask,
    ReviewResult,
    ReviewVerdict,
    SourceInfo,
    SynthesisResult,
)
from crossmarket_intel.tools.entity_kb import get_entity_by_name, KNOWN_ENTITIES


# ---------------------------------------------------------------------------
# Config tests
# ---------------------------------------------------------------------------


class TestConfig:
    def test_default_models(self):
        s = Settings()
        assert "claude" in s.get_model(AgentRole.ORCHESTRATOR)
        assert "claude" in s.get_model(AgentRole.RESEARCHER)

    def test_market_regions(self):
        assert MarketRegion.CN.value == "cn"
        assert MarketRegion.DE.value == "de"
        assert MarketRegion.EN.value == "en"


# ---------------------------------------------------------------------------
# Schema tests
# ---------------------------------------------------------------------------


class TestSchemas:
    def test_research_plan_serialization(self):
        plan = ResearchPlan(
            original_query="比亚迪在欧洲市场的定价策略",
            detected_language="zh",
            analysis_type="competitive_analysis",
            sub_tasks=[
                ResearchSubTask(
                    id="cn_pricing_01",
                    region="cn",
                    query="比亚迪 欧洲出口 定价策略 2025",
                    query_en="BYD European export pricing strategy 2025",
                    focus="Domestic vs export pricing differential",
                    priority=1,
                ),
                ResearchSubTask(
                    id="de_pricing_01",
                    region="de",
                    query="BYD Preise Deutschland Vergleich VW",
                    query_en="BYD prices Germany comparison VW",
                    focus="German market positioning vs local competitors",
                    priority=1,
                ),
            ],
            regions_involved=["cn", "de", "en"],
            reasoning="Cross-border pricing requires all three regions",
        )
        data = plan.model_dump()
        assert len(data["sub_tasks"]) == 2
        assert data["detected_language"] == "zh"

        # Round-trip
        plan2 = ResearchPlan(**data)
        assert plan2.original_query == plan.original_query

    def test_finding_with_source(self):
        finding = Finding(
            content="BYD Seal is priced at €44,990 in Germany",
            content_original="比亚迪海豹在德国售价44,990欧元",
            source=SourceInfo(
                url="https://example.com",
                title="BYD European pricing",
                language="de",
                source_type="web",
                credibility_score=0.7,
            ),
            relevance_score=0.9,
            task_id="de_pricing_01",
        )
        assert finding.source.language == "de"
        assert finding.relevance_score == 0.9

    def test_entity_mapping(self):
        entity = EntityMapping(
            canonical_name="CATL",
            names={"zh": "宁德时代", "de": "CATL", "en": "Contemporary Amperex Technology"},
            entity_type="company",
        )
        assert entity.names["zh"] == "宁德时代"

    def test_review_verdict_enum(self):
        assert ReviewVerdict.PASS == "pass"
        assert ReviewVerdict.NEEDS_RERESEARCH == "needs_reresearch"

    def test_synthesis_result(self):
        synth = SynthesisResult(
            conflict_ratio=0.15,
            cross_region_insights=["BYD prices 30% lower in China than EU"],
        )
        assert synth.conflict_ratio < 0.3  # below threshold


# ---------------------------------------------------------------------------
# State tests
# ---------------------------------------------------------------------------


class TestState:
    def test_merge_region_findings(self):
        existing = {
            "cn": RegionFindings(
                region="cn",
                findings=[
                    Finding(
                        content="Finding 1",
                        source=SourceInfo(language="zh"),
                        task_id="cn_01",
                    )
                ],
                total_sources_scanned=5,
            )
        }
        new = {
            "cn": RegionFindings(
                region="cn",
                findings=[
                    Finding(
                        content="Finding 2",
                        source=SourceInfo(language="zh"),
                        task_id="cn_02",
                    )
                ],
                total_sources_scanned=3,
            ),
            "de": RegionFindings(
                region="de",
                findings=[
                    Finding(
                        content="Finding DE",
                        source=SourceInfo(language="de"),
                        task_id="de_01",
                    )
                ],
                total_sources_scanned=4,
            ),
        }

        merged = _merge_region_findings(existing, new)
        assert len(merged["cn"].findings) == 2  # existing + new
        assert merged["cn"].total_sources_scanned == 8
        assert len(merged["de"].findings) == 1

    def test_default_state(self):
        state = CrossMarketState()
        assert state.user_query == ""
        assert state.review_iteration == 0
        assert state.region_findings == {}


# ---------------------------------------------------------------------------
# Entity KB tests
# ---------------------------------------------------------------------------


class TestEntityKB:
    def test_known_entities_not_empty(self):
        assert len(KNOWN_ENTITIES) > 20

    def test_lookup_by_chinese_name(self):
        entity = get_entity_by_name("宁德时代")
        assert entity is not None
        assert entity.canonical_name == "CATL"

    def test_lookup_by_english_name(self):
        entity = get_entity_by_name("BYD")
        assert entity is not None
        assert entity.names["zh"] == "比亚迪"

    def test_lookup_by_german_name(self):
        entity = get_entity_by_name("Robert Bosch GmbH")
        assert entity is not None
        assert entity.canonical_name == "Bosch"

    def test_lookup_case_insensitive(self):
        entity = get_entity_by_name("catl")
        assert entity is not None

    def test_lookup_not_found(self):
        entity = get_entity_by_name("Nonexistent Company XYZ")
        assert entity is None

    def test_all_entities_have_required_fields(self):
        for entity in KNOWN_ENTITIES:
            assert entity.canonical_name
            assert entity.entity_type in ("company", "technology", "regulation", "product")
            assert "zh" in entity.names or "de" in entity.names or "en" in entity.names
