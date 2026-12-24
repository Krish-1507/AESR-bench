"""Baseline no-op adapter for verifying hidden tests fail on base commits."""

from __future__ import annotations

from runner.execution_runner import AgentContext, AgentRunOutput, CostMetrics


class NoOpAdapter:
    """Makes zero edits and claims zero changes."""

    def run(self, context: AgentContext) -> AgentRunOutput:
        return AgentRunOutput(
            report_markdown="No changes made.",
            cost_metrics=CostMetrics(agent_turns=1, tool_calls=0),
        )
