"""Pydantic models used across parsing, detection, scoring, and reporting."""

from __future__ import annotations

from collections import Counter
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Severity = Literal["low", "medium", "high", "critical"]
Tier = Literal["low", "medium", "high", "critical"]
DatabaseClassification = Literal["internal", "confidential", "restricted"]
DependencyType = Literal["http", "database", "queue", "grpc", "other"]

TIER_ORDER: dict[str, int] = {"low": 1, "medium": 2, "high": 3, "critical": 4}
SEVERITY_ORDER: dict[str, int] = {"low": 1, "medium": 2, "high": 3, "critical": 4}


class SystemInfo(BaseModel):
    """Metadata describing the system under analysis."""

    model_config = ConfigDict(extra="forbid")

    name: str
    version: str
    owner: str | None = None


class ServiceConfig(BaseModel):
    """Contract definition for a single service boundary."""

    model_config = ConfigDict(extra="forbid")

    owner: str
    tier: Tier
    domain: str | None = None
    owns_databases: list[str] = Field(default_factory=list)
    allowed_dependencies: list[str] = Field(default_factory=list)
    forbidden_dependencies: list[str] = Field(default_factory=list)

    @field_validator("owns_databases", "allowed_dependencies", "forbidden_dependencies", mode="before")
    @classmethod
    def _ensure_list(cls, value: Any) -> list[str]:
        if value is None:
            return []
        if isinstance(value, list):
            return value
        raise TypeError("expected a list")


class DatabaseConfig(BaseModel):
    """Ownership and classification metadata for a database."""

    model_config = ConfigDict(extra="forbid")

    owner_service: str
    classification: DatabaseClassification = "internal"


class GlobalRules(BaseModel):
    """Global governance switches that enable or disable rule families."""

    model_config = ConfigDict(extra="forbid")

    no_cross_service_database_access: bool = True
    critical_services_require_explicit_dependencies: bool = True
    lower_tier_cannot_call_higher_tier_without_exception: bool = True


class ArchitectureContract(BaseModel):
    """Top-level architecture contract loaded from YAML."""

    model_config = ConfigDict(extra="forbid")

    system: SystemInfo
    services: dict[str, ServiceConfig]
    databases: dict[str, DatabaseConfig] = Field(default_factory=dict)
    global_rules: GlobalRules = Field(default_factory=GlobalRules)

    @model_validator(mode="after")
    def _validate_links(self) -> "ArchitectureContract":
        missing_owners = [name for name, db in self.databases.items() if db.owner_service not in self.services]
        if missing_owners:
            raise ValueError(
                "databases reference unknown owner_service values: " + ", ".join(sorted(missing_owners))
            )
        for service_name, service in self.services.items():
            for db_name in service.owns_databases:
                if db_name not in self.databases:
                    raise ValueError(f"service '{service_name}' owns unknown database '{db_name}'")
        return self


class RuntimeDependency(BaseModel):
    """A single observed dependency edge extracted from runtime data."""

    model_config = ConfigDict(extra="forbid")

    source: str
    target: str
    type: DependencyType = "other"
    protocol: str | None = None
    calls: int = 0
    p95_latency_ms: int = 0

    @field_validator("calls", "p95_latency_ms", mode="before")
    @classmethod
    def _coerce_int(cls, value: Any) -> int:
        if value is None:
            return 0
        return int(value)

    @model_validator(mode="after")
    def _validate_positive(self) -> "RuntimeDependency":
        if self.calls < 0:
            raise ValueError("calls must be non-negative")
        if self.p95_latency_ms < 0:
            raise ValueError("p95_latency_ms must be non-negative")
        return self


class RuntimeDependencyFile(BaseModel):
    """Container for the runtime dependency export."""

    model_config = ConfigDict(extra="forbid")

    generated_at: str
    source: str
    window: str
    dependencies: list[RuntimeDependency] = Field(default_factory=list)


class ViolationCandidate(BaseModel):
    """Intermediate rule finding that still needs risk scoring."""

    model_config = ConfigDict(extra="forbid")

    violation_type: str
    source: str
    target: str
    reason: str
    recommendation: str
    evidence: dict[str, Any] = Field(default_factory=dict)
    base_score: int
    severity_hint: Severity | None = None


class Violation(BaseModel):
    """Final scored violation emitted by the detector."""

    model_config = ConfigDict(extra="forbid")

    id: str
    type: str
    source: str
    target: str
    severity: Severity
    risk_score: int
    reason: str
    recommendation: str
    evidence: dict[str, Any] = Field(default_factory=dict)


class MissingDependency(BaseModel):
    """A declared dependency that was not observed in the runtime sample."""

    model_config = ConfigDict(extra="forbid")

    source: str
    target: str
    severity: Severity = "low"
    risk_score: int = 10
    reason: str
    recommendation: str
    evidence: dict[str, Any] = Field(default_factory=dict)


class ScanSummary(BaseModel):
    """High-level counts and risk summary for the scan."""

    model_config = ConfigDict(extra="forbid")

    total_observed_dependencies: int
    total_violations: int
    total_missing_dependencies: int
    highest_risk: Severity
    severity_counts: dict[Severity, int]


class ScanResult(BaseModel):
    """Full scan result returned by the detector and reporters."""

    model_config = ConfigDict(extra="forbid")

    system_name: str
    generated_at: str
    runtime_window: str
    summary: ScanSummary
    violations: list[Violation]
    missing_dependencies: list[MissingDependency] = Field(default_factory=list)
    graph: str


def severity_from_score(score: int) -> Severity:
    """Convert a numeric risk score into a severity band."""

    if score >= 80:
        return "critical"
    if score >= 50:
        return "high"
    if score >= 25:
        return "medium"
    return "low"


def highest_severity(values: list[Severity]) -> Severity:
    """Return the highest severity in a list, defaulting to low."""

    if not values:
        return "low"
    return max(values, key=lambda severity: SEVERITY_ORDER[severity])


def count_severities(violations: list[Violation], missing_dependencies: list[MissingDependency]) -> dict[Severity, int]:
    """Count severities for the summary table.

    Missing dependencies are tracked separately in the current MVP, so only
    violations contribute to the severity histogram.
    """

    counts = Counter({"low": 0, "medium": 0, "high": 0, "critical": 0})
    for violation in violations:
        counts[violation.severity] += 1
    return {severity: counts[severity] for severity in ("critical", "high", "medium", "low")}
