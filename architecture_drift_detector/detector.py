"""High-level orchestration for parsing, rule evaluation, and scoring."""

from __future__ import annotations

from .graph import generate_mermaid_graph
from .models import (
    ArchitectureContract,
    RuntimeDependencyFile,
    ScanResult,
    ScanSummary,
    ViolationCandidate,
    count_severities,
    highest_severity,
)
from .rules import RuleContext, run_rules
from .scorer import RiskScorer


class DriftDetector:
    """Run a complete drift scan from inputs to final report data."""

    def __init__(self) -> None:
        self.scorer = RiskScorer()

    def scan(
        self,
        architecture: ArchitectureContract,
        runtime: RuntimeDependencyFile,
        include_missing: bool = False,
    ) -> ScanResult:
        """Execute the full detection pipeline."""

        context = RuleContext(architecture=architecture, runtime=runtime)
        candidates, missing_candidates = run_rules(context)
        deduped_candidates = self._dedupe_candidates(candidates)

        scored_violations = [
            self.scorer.score_violation(candidate, architecture, runtime)
            for candidate in deduped_candidates
        ]
        scored_missing = [
            self.scorer.score_missing(candidate, architecture, runtime)
            for candidate in missing_candidates
        ]

        violation_pairs = {(violation.source, violation.target) for violation in scored_violations}
        graph = generate_mermaid_graph(architecture, runtime, violation_pairs)
        severity_counts = count_severities(scored_violations, [])

        summary = ScanSummary(
            total_observed_dependencies=len(runtime.dependencies),
            total_violations=len(scored_violations),
            total_missing_dependencies=len(scored_missing),
            highest_risk=highest_severity([violation.severity for violation in scored_violations]),
            severity_counts=severity_counts,
        )

        return ScanResult(
            system_name=architecture.system.name,
            generated_at=runtime.generated_at,
            runtime_window=runtime.window,
            summary=summary,
            violations=scored_violations,
            missing_dependencies=scored_missing if include_missing else [],
            graph=graph,
        )

    @staticmethod
    def _dedupe_candidates(candidates: list[ViolationCandidate]) -> list[ViolationCandidate]:
        """Keep only the highest-risk finding for each source/target pair."""

        by_pair: dict[tuple[str, str], ViolationCandidate] = {}
        for candidate in candidates:
            key = (candidate.source, candidate.target)
            existing = by_pair.get(key)
            if existing is None or candidate.base_score > existing.base_score:
                # Prefer the stronger finding so the report stays focused.
                by_pair[key] = candidate
        return list(by_pair.values())
