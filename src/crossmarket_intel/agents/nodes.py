"""Agent node implementations for the LangGraph pipeline.

Each function is a LangGraph node that reads from and writes to CrossMarketState.
"""

from __future__ import annotations

import json
import time

import structlog
from langchain_core.messages import HumanMessage, SystemMessage

from crossmarket_intel.config import AgentRole, settings
from crossmarket_intel.graph.state import CrossMarketState
from crossmarket_intel.models.llm_factory import get_llm
from crossmarket_intel.models.schemas import (
    FinalReport,
    RegionFindings,
    ResearchPlan,
    ReviewResult,
    ReviewVerdict,
    SynthesisResult,
)
from crossmarket_intel.prompts.templates import (
    ORCHESTRATOR_HUMAN,
    ORCHESTRATOR_SYSTEM,
    RESEARCHER_HUMAN,
    RESEARCHER_SYSTEM,
    REVIEWER_HUMAN,
    REVIEWER_SYSTEM,
    SYNTHESIZER_HUMAN,
    SYNTHESIZER_SYSTEM,
    WRITER_HUMAN,
    WRITER_SYSTEM,
)
from crossmarket_intel.tools.search import TOOLS_BY_REGION

logger = structlog.get_logger()


def _call_llm_structured(role: AgentRole, system: str, human: str, response_model: type):
    """Call an LLM with structured output parsing."""
    llm = get_llm(role)
    structured_llm = llm.with_structured_output(response_model)
    messages = [SystemMessage(content=system), HumanMessage(content=human)]
    return structured_llm.invoke(messages)


# ---------------------------------------------------------------------------
# Orchestrator
# ---------------------------------------------------------------------------


def orchestrator_node(state: CrossMarketState) -> dict:
    """Decompose user query into a multi-region research plan."""
    logger.info("orchestrator_start", query=state.user_query)

    plan = _call_llm_structured(
        role=AgentRole.ORCHESTRATOR,
        system=ORCHESTRATOR_SYSTEM,
        human=ORCHESTRATOR_HUMAN.format(user_query=state.user_query),
        response_model=ResearchPlan,
    )

    logger.info(
        "orchestrator_done",
        regions=plan.regions_involved,
        num_tasks=len(plan.sub_tasks),
    )

    return {
        "research_plan": plan,
        "current_step": "researching",
    }


# ---------------------------------------------------------------------------
# Researchers (one node per region, run in parallel)
# ---------------------------------------------------------------------------


def _make_researcher_node(region: str):
    """Factory: creates a researcher node for a specific region."""

    region_config = {
        "cn": {"region_name": "Chinese", "language": "Chinese (Simplified)"},
        "de": {"region_name": "German", "language": "German"},
        "en": {"region_name": "Global/English", "language": "English"},
    }

    def researcher_node(state: CrossMarketState) -> dict:
        """Execute research for a specific region."""
        config = region_config[region]
        plan = state.research_plan
        if plan is None:
            return {"errors": [f"No research plan available for {region} researcher"]}

        # Filter sub-tasks for this region
        my_tasks = [t for t in plan.sub_tasks if t.region == region]
        if not my_tasks:
            logger.info("researcher_skip", region=region, reason="no_tasks")
            return {}

        logger.info("researcher_start", region=region, num_tasks=len(my_tasks))
        start = time.time()

        # Get tools for this region
        tools = TOOLS_BY_REGION.get(region, [])
        llm = get_llm(AgentRole.RESEARCHER).bind_tools(tools)

        # Execute research via tool-calling agent
        system = RESEARCHER_SYSTEM.format(
            region_name=config["region_name"],
            region=region,
            language=config["language"],
        )
        human = RESEARCHER_HUMAN.format(sub_tasks_json=json.dumps([t.model_dump() for t in my_tasks], ensure_ascii=False, indent=2))

        messages = [SystemMessage(content=system), HumanMessage(content=human)]

        # Simple ReAct loop: call LLM → execute tools → feed results back
        findings_raw = []
        for _ in range(10):  # max tool-call iterations
            response = llm.invoke(messages)
            messages.append(response)

            if not response.tool_calls:
                break

            for tc in response.tool_calls:
                tool_fn = next((t for t in tools if t.name == tc["name"]), None)
                if tool_fn is None:
                    continue
                result = tool_fn.invoke(tc["args"])
                findings_raw.extend(result if isinstance(result, list) else [result])
                # Feed tool result back as a tool message
                from langchain_core.messages import ToolMessage
                messages.append(ToolMessage(content=json.dumps(result, ensure_ascii=False, default=str), tool_call_id=tc["id"]))

        # Parse final response into structured findings
        duration = time.time() - start

        # Use the LLM to structure raw findings
        structured_llm = get_llm(AgentRole.RESEARCHER).with_structured_output(RegionFindings)
        structure_prompt = f"""Based on the research you just conducted for region '{region}',
structure ALL findings into a RegionFindings object. Raw search results:
{json.dumps(findings_raw[:20], ensure_ascii=False, default=str)[:8000]}

Tasks completed: {json.dumps([t.model_dump() for t in my_tasks], ensure_ascii=False)}"""

        try:
            region_findings = structured_llm.invoke(
                [SystemMessage(content=system), HumanMessage(content=structure_prompt)]
            )
            region_findings.research_duration_seconds = duration
            region_findings.region = region
        except Exception as e:
            logger.error("researcher_structure_failed", region=region, error=str(e))
            region_findings = RegionFindings(
                region=region,
                research_duration_seconds=duration,
                total_sources_scanned=len(findings_raw),
            )

        logger.info("researcher_done", region=region, findings=len(region_findings.findings), duration=f"{duration:.1f}s")

        return {
            "region_findings": {region: region_findings},
            "current_step": f"researched_{region}",
        }

    researcher_node.__name__ = f"researcher_{region}"
    return researcher_node


# Create the three researcher nodes
researcher_cn = _make_researcher_node("cn")
researcher_de = _make_researcher_node("de")
researcher_en = _make_researcher_node("en")


# ---------------------------------------------------------------------------
# Cross-Lingual Synthesizer
# ---------------------------------------------------------------------------


def synthesizer_node(state: CrossMarketState) -> dict:
    """Merge findings across regions with entity alignment and conflict detection."""
    logger.info("synthesizer_start", regions=list(state.region_findings.keys()))

    findings_json = json.dumps(
        {r: f.model_dump() for r, f in state.region_findings.items()},
        ensure_ascii=False,
        indent=2,
        default=str,
    )
    # Truncate if too long
    if len(findings_json) > 30000:
        findings_json = findings_json[:30000] + "\n... [truncated]"

    synthesis = _call_llm_structured(
        role=AgentRole.SYNTHESIZER,
        system=SYNTHESIZER_SYSTEM.format(conflict_threshold=settings.conflict_threshold),
        human=SYNTHESIZER_HUMAN.format(findings_json=findings_json),
        response_model=SynthesisResult,
    )

    logger.info(
        "synthesizer_done",
        merged=len(synthesis.merged_findings),
        entities=len(synthesis.entity_mappings),
        conflicts=len(synthesis.conflicts),
        conflict_ratio=f"{synthesis.conflict_ratio:.2f}",
    )

    return {
        "synthesis": synthesis,
        "current_step": "reviewing",
    }


# ---------------------------------------------------------------------------
# Fact-Check Reviewer
# ---------------------------------------------------------------------------


def reviewer_node(state: CrossMarketState) -> dict:
    """Validate synthesis and decide whether to pass, re-research, or revise."""
    logger.info("reviewer_start", iteration=state.review_iteration)

    synthesis = state.synthesis
    plan = state.research_plan
    if synthesis is None or plan is None:
        return {"errors": ["Missing synthesis or plan for reviewer"]}

    review = _call_llm_structured(
        role=AgentRole.REVIEWER,
        system=REVIEWER_SYSTEM.format(
            max_iterations=settings.max_research_iterations,
            current_iteration=state.review_iteration,
        ),
        human=REVIEWER_HUMAN.format(
            synthesis_json=json.dumps(synthesis.model_dump(), ensure_ascii=False, indent=2, default=str)[:20000],
            plan_json=json.dumps(plan.model_dump(), ensure_ascii=False, indent=2),
        ),
        response_model=ReviewResult,
    )

    logger.info("reviewer_done", verdict=review.verdict, issues=len(review.issues))

    return {
        "review": review,
        "review_iteration": state.review_iteration + 1,
        "current_step": "reviewed",
    }


# ---------------------------------------------------------------------------
# Report Writer
# ---------------------------------------------------------------------------


def writer_node(state: CrossMarketState) -> dict:
    """Generate the final structured report."""
    logger.info("writer_start")

    synthesis = state.synthesis
    plan = state.research_plan
    if synthesis is None or plan is None:
        return {"errors": ["Missing synthesis or plan for writer"]}

    report = _call_llm_structured(
        role=AgentRole.WRITER,
        system=WRITER_SYSTEM.format(output_language=state.output_language),
        human=WRITER_HUMAN.format(
            synthesis_json=json.dumps(synthesis.model_dump(), ensure_ascii=False, indent=2, default=str)[:20000],
            entities_json=json.dumps(
                [e.model_dump() for e in synthesis.entity_mappings], ensure_ascii=False, indent=2
            ),
            plan_json=json.dumps(plan.model_dump(), ensure_ascii=False, indent=2),
        ),
        response_model=FinalReport,
    )

    report.total_sources = sum(len(f.findings) for f in state.region_findings.values())
    report.regions_covered = list(state.region_findings.keys())

    logger.info("writer_done", sections=len(report.sections), sources=report.total_sources)

    return {
        "report": report,
        "current_step": "complete",
    }
