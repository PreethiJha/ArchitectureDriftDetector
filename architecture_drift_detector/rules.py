"""Rule engine for detecting architecture drift from runtime dependencies."""

from __future__ import annotations

from dataclasses import dataclass

from .models import (
    ArchitectureContract,
    MissingDependency,
    RuntimeDependency,
    RuntimeDependencyFile,
    ViolationCandidate,
    TIER_ORDER,
)


@dataclass(slots=True)
class RuleContext:
    """Convenience wrapper around the contract and runtime inputs."""

    architecture: ArchitectureContract
    runtime: RuntimeDependencyFile

    @property
    def services(self) -> dict[str, object]:
        return self.architecture.services

    @property
    def databases(self) -> dict[str, object]:
        return self.architecture.databases

    def service_for_database(self, database_name: str) -> str | None:
        db = self.architecture.databases.get(database_name)
        return db.owner_service if db else None

    def source_service(self, dependency: RuntimeDependency) -> object | None:
        return self.architecture.services.get(dependency.source)

    def target_service(self, dependency: RuntimeDependency) -> object | None:
        return self.architecture.services.get(dependency.target)

    def target_database(self, dependency: RuntimeDependency) -> object | None:
        return self.architecture.databases.get(dependency.target)


class BaseRule:
    """Base class for all rule implementations."""

    name = "base"

    def evaluate(self, context: RuleContext) -> list[ViolationCandidate | MissingDependency]:
        raise NotImplementedError


class CrossServiceDatabaseAccessRule(BaseRule):
    """Flag database access that bypasses service ownership boundaries."""

    name = "cross_service_database_access"

    def evaluate(self, context: RuleContext) -> list[ViolationCandidate]:
        findings: list[ViolationCandidate] = []
        for dependency in context.runtime.dependencies:
            if dependency.type != "database":
                continue
            database = context.architecture.databases.get(dependency.target)
            if database is None:
                continue
            if database.owner_service == dependency.source:
                continue
            sensitive = database.classification in {"confidential", "restricted"}
            base_score = 95 if sensitive else 80
            violation_type = "restricted_data_boundary_violation" if sensitive else "cross_service_database_access"
            reason = (
                f"{dependency.source} directly accesses {dependency.target}, which is owned by {database.owner_service}."
                if not sensitive
                else f"{dependency.source} directly accesses restricted data in {dependency.target}."
            )
            recommendation = (
                f"Route {dependency.target} access through {database.owner_service} or expose an approved data product."
                if not sensitive
                else "Expose approved customer or business aggregates through a governed data product."
            )
            findings.append(
                ViolationCandidate(
                    violation_type=violation_type,
                    source=dependency.source,
                    target=dependency.target,
                    reason=reason,
                    recommendation=recommendation,
                    evidence={
                        "dependency_type": dependency.type,
                        "database_owner": database.owner_service,
                        "classification": database.classification,
                    },
                    base_score=base_score,
                )
            )
        return findings


class ForbiddenDependencyRule(BaseRule):
    """Flag dependencies that are explicitly forbidden in the contract."""

    name = "forbidden_dependency"

    def evaluate(self, context: RuleContext) -> list[ViolationCandidate]:
        findings: list[ViolationCandidate] = []
        for dependency in context.runtime.dependencies:
            source = context.architecture.services.get(dependency.source)
            if source is None:
                continue
            if dependency.target not in source.forbidden_dependencies:
                continue
            base_score = 70
            target_name = dependency.target
            target_database = context.architecture.databases.get(target_name)
            if target_database and target_database.classification == "restricted":
                base_score = 95
            elif target_database and target_database.classification == "confidential":
                base_score = 80
            findings.append(
                ViolationCandidate(
                    violation_type="forbidden_dependency",
                    source=dependency.source,
                    target=dependency.target,
                    reason=f"{dependency.source} is explicitly forbidden from calling {dependency.target}.",
                    recommendation="Move the dependency behind an approved orchestration or gateway boundary.",
                    evidence={
                        "forbidden_dependencies": source.forbidden_dependencies,
                        "dependency_type": dependency.type,
                    },
                    base_score=base_score,
                )
            )
        return findings


class TierViolationRule(BaseRule):
    """Flag lower-tier services calling higher-tier services."""

    name = "tier_violation"

    def evaluate(self, context: RuleContext) -> list[ViolationCandidate]:
        findings: list[ViolationCandidate] = []
        if not context.architecture.global_rules.lower_tier_cannot_call_higher_tier_without_exception:
            return findings
        for dependency in context.runtime.dependencies:
            source = context.architecture.services.get(dependency.source)
            target = context.architecture.services.get(dependency.target)
            if source is None or target is None:
                continue
            if TIER_ORDER[source.tier] >= TIER_ORDER[target.tier]:
                continue
            findings.append(
                ViolationCandidate(
                    violation_type="tier_violation",
                    source=dependency.source,
                    target=dependency.target,
                    reason=(
                        f"{dependency.source} has tier {source.tier} and is calling higher-tier {dependency.target} ({target.tier})."
                    ),
                    recommendation="Add an explicit exception or move the dependency to a lower-tier boundary.",
                    evidence={
                        "source_tier": source.tier,
                        "target_tier": target.tier,
                        "dependency_type": dependency.type,
                    },
                    base_score=50,
                )
            )
        return findings


class UnexpectedDependencyRule(BaseRule):
    """Flag observed dependencies not declared as allowed in the contract."""

    name = "unexpected_dependency"

    def evaluate(self, context: RuleContext) -> list[ViolationCandidate]:
        findings: list[ViolationCandidate] = []
        for dependency in context.runtime.dependencies:
            source = context.architecture.services.get(dependency.source)
            if source is None:
                continue
            if dependency.target in source.allowed_dependencies:
                continue
            if dependency.type == "database":
                database = context.architecture.databases.get(dependency.target)
                if database and database.owner_service == dependency.source:
                    continue
                if database and database.owner_service != dependency.source:
                    continue
            findings.append(
                ViolationCandidate(
                    violation_type="unexpected_dependency",
                    source=dependency.source,
                    target=dependency.target,
                    reason=f"{dependency.source} observed an undeclared dependency on {dependency.target}.",
                    recommendation="Declare the dependency, remove it, or document the exception policy.",
                    evidence={
                        "allowed_dependencies": source.allowed_dependencies,
                        "dependency_type": dependency.type,
                    },
                    base_score=40,
                )
            )
        return findings


class MissingObservedDependencyRule(BaseRule):
    """Flag allowed dependencies that were absent from the runtime sample."""

    name = "missing_observed_dependency"

    def evaluate(self, context: RuleContext) -> list[MissingDependency]:
        observed_by_source: dict[str, set[str]] = {}
        for dependency in context.runtime.dependencies:
            observed_by_source.setdefault(dependency.source, set()).add(dependency.target)

        missing: list[MissingDependency] = []
        for service_name, service in context.architecture.services.items():
            observed_targets = observed_by_source.get(service_name, set())
            for target in service.allowed_dependencies:
                if target in observed_targets:
                    continue
                missing.append(
                    MissingDependency(
                        source=service_name,
                        target=target,
                        reason=f"{service_name} declares {target} but no runtime dependency was observed in the sample window.",
                        recommendation="Confirm whether the dependency is unused, gated, or under-sampled.",
                        evidence={
                            "allowed_dependencies": service.allowed_dependencies,
                            "observed_targets": sorted(observed_targets),
                        },
                    )
                )
        return missing


DEFAULT_RULES: tuple[BaseRule, ...] = (
    CrossServiceDatabaseAccessRule(),
    ForbiddenDependencyRule(),
    TierViolationRule(),
    UnexpectedDependencyRule(),
    MissingObservedDependencyRule(),
)


def run_rules(context: RuleContext) -> tuple[list[ViolationCandidate], list[MissingDependency]]:
    """Execute all default rules and split violation candidates from misses."""

    violation_candidates: list[ViolationCandidate] = []
    missing_dependencies: list[MissingDependency] = []
    for rule in DEFAULT_RULES:
        findings = rule.evaluate(context)
        if not findings:
            continue
        if isinstance(findings[0], MissingDependency):
            missing_dependencies.extend(findings)  # type: ignore[arg-type]
        else:
            violation_candidates.extend(findings)  # type: ignore[arg-type]
    return violation_candidates, missing_dependencies
