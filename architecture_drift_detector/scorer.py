"""Risk scoring for rule candidates."""

from __future__ import annotations

from .models import (
    ArchitectureContract,
    MissingDependency,
    RuntimeDependencyFile,
    Violation,
    ViolationCandidate,
    severity_from_score,
)


BASE_SCORES: dict[str, int] = {
    "missing_observed_dependency": 10,
    "unexpected_dependency": 40,
    "tier_violation": 50,
    "forbidden_dependency": 70,
    "cross_service_database_access": 80,
    "restricted_data_boundary_violation": 95,
}


class RiskScorer:
    """Convert rule candidates into final scored violations."""

    def score_violation(
        self,
        candidate: ViolationCandidate,
        architecture: ArchitectureContract,
        runtime: RuntimeDependencyFile,
    ) -> Violation:
        score = candidate.base_score or BASE_SCORES.get(candidate.violation_type, 0)
        source_service = architecture.services.get(candidate.source)
        target_service = architecture.services.get(candidate.target)
        target_database = architecture.databases.get(candidate.target)
        target_database_owner = None
        if target_database is not None:
            target_database_owner = architecture.services.get(target_database.owner_service)

        # Service criticality and sensitive data ownership both increase risk.
        if source_service and source_service.tier == "critical":
            score += 10
        if target_service and target_service.tier == "critical":
            score += 10
        if target_database_owner and target_database_owner.tier == "critical":
            score += 10
        if target_database and target_database.classification == "restricted":
            score += 15

        for dependency in runtime.dependencies:
            if dependency.source == candidate.source and dependency.target == candidate.target:
                # High volume or slow dependencies deserve slightly higher scrutiny.
                if dependency.p95_latency_ms > 250:
                    score += 5
                if dependency.calls > 10_000:
                    score += 5
                break

        score = min(score, 100)
        return Violation(
            id=self._make_id(candidate.source, candidate.target, candidate.violation_type),
            type=candidate.violation_type,
            source=candidate.source,
            target=candidate.target,
            severity=severity_from_score(score),
            risk_score=score,
            reason=candidate.reason,
            recommendation=candidate.recommendation,
            evidence=candidate.evidence,
        )

    def score_missing(
        self,
        candidate: MissingDependency,
        architecture: ArchitectureContract,
        runtime: RuntimeDependencyFile,
    ) -> MissingDependency:
        score = candidate.risk_score
        source_service = architecture.services.get(candidate.source)
        target_service = architecture.services.get(candidate.target)
        # Missing dependencies are low-risk by default, with a small boost
        # when either side is a critical service.
        if source_service and source_service.tier == "critical":
            score += 10
        if target_service and target_service.tier == "critical":
            score += 10
        score = min(score, 100)
        return MissingDependency(
            source=candidate.source,
            target=candidate.target,
            severity=severity_from_score(score),
            risk_score=score,
            reason=candidate.reason,
            recommendation=candidate.recommendation,
            evidence=candidate.evidence,
        )

    @staticmethod
    def _make_id(source: str, target: str, violation_type: str) -> str:
        """Create a stable identifier for a violation."""

        return f"{violation_type}:{source}->{target}"
