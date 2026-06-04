

# Architecture Drift Detector — Product & Technical Specification

## 1. Project Summary

**Architecture Drift Detector** is a platform engineering tool that compares a system’s **intended architecture** against its **observed runtime dependencies** to detect hidden coupling, service-boundary violations, unauthorized database access, and architecture drift.

The goal is to help engineering teams keep architecture diagrams and service ownership models aligned with reality.

This project demonstrates Staff-level engineering capabilities across:

- platform engineering
- distributed systems
- architecture governance
- service ownership
- dependency management
- production-readiness automation
- CI/CD quality gates
- technical decision-making

---

## 2. Problem Statement

In growing engineering organizations, architecture diagrams often become stale. Services evolve quickly, teams add shortcuts, dependencies grow organically, and ownership boundaries become unclear.

Common problems:

- A service directly calls another team’s database.
- A frontend bypasses a domain API and calls an internal service directly.
- A low-tier service depends on a critical checkout service.
- Teams introduce runtime dependencies not captured in design docs.
- Architecture review happens manually and inconsistently.
- Platform teams discover service coupling only during incidents or migrations.

This tool treats architecture as a living contract.

It enables teams to define the intended architecture in code and compare it against actual runtime behavior.

---

## 3. Target Users

### Primary Users

1. **Staff Engineers**
   - Want visibility into service coupling and architecture violations.
   - Need to guide teams without manually reviewing every dependency.

2. **Platform Engineering Teams**
   - Want to enforce service boundaries and production-readiness standards.
   - Need lightweight governance without slowing developers down.

3. **Engineering Managers**
   - Want ownership clarity, risk visibility, and migration planning support.

4. **Service Owners**
   - Want to understand whether their service is compliant with architecture expectations.

---

## 4. Core Use Cases

### Use Case 1: Detect Unauthorized Runtime Dependency

A service contract says:

```yaml
checkout-service:
  allowed_dependencies:
    - order-service
    - payment-service
```

Runtime logs show:

```json
{
  "source": "checkout-service",
  "target": "inventory-db",
  "type": "database"
}
```

The tool flags this as a violation because `checkout-service` is directly accessing `inventory-db`.

---

### Use Case 2: Detect Missing Declared Dependency

Architecture contract declares:

```yaml
checkout-service:
  allowed_dependencies:
    - payment-service
```

But runtime evidence shows no calls from `checkout-service` to `payment-service`.

The tool reports this as a missing observed dependency.

This may indicate:

- stale architecture contract
- unused dependency
- feature flag disabled
- insufficient runtime sample window

---

### Use Case 3: Detect Boundary Violation

Architecture rule:

```yaml
rules:
  - name: Services must not access another service's database
    type: no_cross_service_db_access
```

Observed dependency:

```json
{
  "source": "recommendation-service",
  "target": "orders-db",
  "type": "database"
}
```

The tool flags a service-boundary violation.

---

### Use Case 4: CI/CD Architecture Gate

During a pull request, a service adds a new dependency.

The CI job runs:

```bash
architecture-drift-detector scan \
  --contract examples/architecture.yaml \
  --runtime examples/runtime_dependencies.json \
  --fail-on high
```

If a high-risk violation is detected, the PR check fails.

---

## 5. MVP Scope

The MVP should be small, demoable, and strong enough for GitHub.

### MVP Inputs

1. `architecture.yaml`
   - Defines intended service architecture.
   - Defines service owners, tiers, allowed dependencies, forbidden dependencies, and database ownership.

2. `runtime_dependencies.json`
   - Represents observed runtime dependencies.
   - Can be generated from logs, traces, service mesh data, or mocked examples.

3. Optional `rules.yaml`
   - Defines global architecture governance rules.

### MVP Outputs

1. Terminal drift report.
2. Markdown report.
3. JSON report.
4. Mermaid dependency graph.
5. CI-compatible exit code.

### MVP Capabilities

- Parse intended architecture from YAML.
- Parse observed runtime dependencies from JSON.
- Compare expected vs observed dependencies.
- Detect:
  - unexpected dependencies
  - missing dependencies
  - forbidden dependencies
  - cross-service database access
  - tier violation
  - ownership boundary violation
- Assign risk score.
- Generate human-readable remediation suggestions.
- Generate architecture drift summary.

---

## 6. Non-Goals for MVP

The MVP will not include:

- real-time production ingestion
- full OpenTelemetry integration
- full Kubernetes service discovery
- complex graph database storage
- UI dashboard
- authentication/authorization
- enterprise policy workflow
- automatic codebase scanning

These can be future enhancements.

---

## 7. Example Architecture Contract

File: `examples/architecture.yaml`

```yaml
system:
  name: commerce-platform
  version: "1.0"
  owner: platform-architecture

services:
  checkout-service:
    owner: checkout-team
    tier: critical
    domain: commerce
    owns_databases:
      - checkout-db
    allowed_dependencies:
      - order-service
      - payment-service
      - customer-service
    forbidden_dependencies:
      - inventory-db
      - payment-db

  order-service:
    owner: order-team
    tier: critical
    domain: commerce
    owns_databases:
      - orders-db
    allowed_dependencies:
      - inventory-service
      - notification-service
    forbidden_dependencies:
      - payment-db

  payment-service:
    owner: payments-team
    tier: critical
    domain: payments
    owns_databases:
      - payment-db
    allowed_dependencies:
      - fraud-service
    forbidden_dependencies: []

  inventory-service:
    owner: inventory-team
    tier: high
    domain: supply-chain
    owns_databases:
      - inventory-db
    allowed_dependencies: []
    forbidden_dependencies:
      - payment-service
      - payment-db

  recommendation-service:
    owner: personalization-team
    tier: medium
    domain: personalization
    owns_databases:
      - recommendation-db
    allowed_dependencies:
      - customer-service
      - catalog-service
    forbidden_dependencies:
      - orders-db
      - payment-db

databases:
  checkout-db:
    owner_service: checkout-service
    classification: internal

  orders-db:
    owner_service: order-service
    classification: confidential

  payment-db:
    owner_service: payment-service
    classification: restricted

  inventory-db:
    owner_service: inventory-service
    classification: internal

  recommendation-db:
    owner_service: recommendation-service
    classification: internal

global_rules:
  no_cross_service_database_access: true
  critical_services_require_explicit_dependencies: true
  lower_tier_cannot_call_higher_tier_without_exception: true
```

---

## 8. Example Runtime Dependency Input

File: `examples/runtime_dependencies.json`

```json
{
  "generated_at": "2026-06-04T12:00:00Z",
  "source": "mock-observability-export",
  "window": "24h",
  "dependencies": [
    {
      "source": "checkout-service",
      "target": "order-service",
      "type": "http",
      "protocol": "REST",
      "calls": 12000,
      "p95_latency_ms": 85
    },
    {
      "source": "checkout-service",
      "target": "payment-service",
      "type": "http",
      "protocol": "REST",
      "calls": 8500,
      "p95_latency_ms": 140
    },
    {
      "source": "checkout-service",
      "target": "inventory-db",
      "type": "database",
      "protocol": "postgres",
      "calls": 3000,
      "p95_latency_ms": 65
    },
    {
      "source": "recommendation-service",
      "target": "orders-db",
      "type": "database",
      "protocol": "postgres",
      "calls": 1800,
      "p95_latency_ms": 220
    },
    {
      "source": "inventory-service",
      "target": "payment-service",
      "type": "http",
      "protocol": "REST",
      "calls": 90,
      "p95_latency_ms": 300
    }
  ]
}
```

---

## 9. Drift Detection Rules

### Rule 1: Unexpected Dependency

An observed dependency is unexpected when:

```text
observed target is not in source.allowed_dependencies
```

Exception:

- target is a database owned by the same source service
- dependency is explicitly allowed by exception policy

Severity:

- `medium` by default
- `high` if source service is critical
- `critical` if dependency involves restricted data

---

### Rule 2: Forbidden Dependency

A dependency is forbidden when:

```text
observed target is in source.forbidden_dependencies
```

Severity:

- `high` by default
- `critical` if the dependency touches restricted data or critical payment systems

---

### Rule 3: Cross-Service Database Access

A database access violation occurs when:

```text
observed dependency type == database
and target database owner_service != source service
```

Example:

```text
recommendation-service -> orders-db
```

If `orders-db` is owned by `order-service`, this is a violation.

Severity:

- `high` by default
- `critical` if database classification is `restricted`

---

### Rule 4: Missing Observed Dependency

A dependency is missing when:

```text
declared allowed dependency does not appear in runtime dependencies
```

Severity:

- `low`

Rationale:

This may simply mean the dependency was unused during the observation window.

---

### Rule 5: Tier Violation

If lower-tier services are not allowed to call higher-tier services without approval:

```text
source tier is lower than target tier
```

Example:

```text
inventory-service: high
payment-service: critical
```

If `inventory-service` calls `payment-service`, this may be flagged.

Severity:

- `medium` by default
- `high` if no exception exists

---

## 10. Risk Scoring

Each violation should receive a risk score from 0 to 100.

### Suggested Scoring

| Violation Type | Base Score |
|---|---:|
| Missing observed dependency | 10 |
| Unexpected dependency | 40 |
| Tier violation | 50 |
| Forbidden dependency | 70 |
| Cross-service database access | 80 |
| Restricted data access violation | 95 |

### Risk Adjustments

Add points for:

| Condition | Additional Score |
|---|---:|
| Source service is critical | +10 |
| Target service/database is critical | +10 |
| P95 latency > 250ms | +5 |
| Calls > 10,000 | +5 |
| Restricted data classification | +15 |

Final score should be capped at 100.

### Risk Bands

| Score | Risk |
|---:|---|
| 0–24 | Low |
| 25–49 | Medium |
| 50–79 | High |
| 80–100 | Critical |

---

## 11. Example Drift Report

File: `reports/drift-report.md`

```markdown
# Architecture Drift Report

System: commerce-platform  
Generated At: 2026-06-04T12:00:00Z  
Runtime Window: 24h  

## Summary

Total Observed Dependencies: 5  
Total Violations: 3  

| Risk | Count |
|---|---:|
| Critical | 1 |
| High | 2 |
| Medium | 0 |
| Low | 1 |

## Violations

### 1. Cross-Service Database Access

**Source:** checkout-service  
**Target:** inventory-db  
**Risk:** High  
**Score:** 90  

checkout-service directly accesses inventory-db, which is owned by inventory-service.

**Why this matters:**  
This bypasses the inventory-service ownership boundary and can create hidden coupling.

**Recommended remediation:**  
Route inventory reads through inventory-service or create an approved read model.

---

### 2. Restricted Data Boundary Violation

**Source:** recommendation-service  
**Target:** orders-db  
**Risk:** Critical  
**Score:** 95  

recommendation-service directly accesses orders-db, which contains confidential order data.

**Recommended remediation:**  
Expose approved customer behavior aggregates through a governed data product or feature store.

---

### 3. Forbidden Dependency

**Source:** inventory-service  
**Target:** payment-service  
**Risk:** High  
**Score:** 70  

inventory-service is explicitly forbidden from calling payment-service.

**Recommended remediation:**  
Move payment-related orchestration into checkout-service or order-service.

---

## Mermaid Dependency Graph

```mermaid
graph TD
  checkout-service --> order-service
  checkout-service --> payment-service
  checkout-service -. violation .-> inventory-db
  recommendation-service -. violation .-> orders-db
  inventory-service -. violation .-> payment-service
```
```

---

## 12. CLI Design

The MVP should expose a CLI.

### Command

```bash
architecture-drift-detector scan \
  --contract examples/architecture.yaml \
  --runtime examples/runtime_dependencies.json \
  --output reports/drift-report.md \
  --json-output reports/drift-report.json \
  --graph-output reports/dependency-graph.mmd \
  --fail-on high
```

### Arguments

| Argument | Required | Description |
|---|---|---|
| `--contract` | Yes | Path to intended architecture YAML |
| `--runtime` | Yes | Path to observed runtime dependency JSON |
| `--output` | No | Markdown report output path |
| `--json-output` | No | JSON report output path |
| `--graph-output` | No | Mermaid graph output path |
| `--fail-on` | No | CI failure threshold: low, medium, high, critical |
| `--include-missing` | No | Include missing observed dependencies |
| `--verbose` | No | Print detailed rule evaluation |

### Exit Codes

| Exit Code | Meaning |
|---:|---|
| 0 | No violations above failure threshold |
| 1 | Violations found above failure threshold |
| 2 | Invalid input |
| 3 | Runtime error |

---

## 13. API Design — Optional Phase 2

For the MVP, CLI is enough.

For a more complete portfolio project, add a REST API.

### Endpoint: Run Drift Scan

```http
POST /v1/scans
Content-Type: application/json
```

Request:

```json
{
  "architecture_contract": {
    "system": {
      "name": "commerce-platform",
      "version": "1.0"
    }
  },
  "runtime_dependencies": {
    "dependencies": []
  },
  "options": {
    "include_missing": true,
    "fail_on": "high"
  }
}
```

Response:

```json
{
  "scan_id": "scan_123",
  "system": "commerce-platform",
  "summary": {
    "total_dependencies": 5,
    "total_violations": 3,
    "highest_risk": "critical"
  },
  "violations": []
}
```

### Endpoint: Get Scan Result

```http
GET /v1/scans/{scan_id}
```

### Endpoint: Get Dependency Graph

```http
GET /v1/scans/{scan_id}/graph
```

---

## 14. Data Model

### Service

```text
Service
- name
- owner
- tier
- domain
- owns_databases[]
- allowed_dependencies[]
- forbidden_dependencies[]
```

### Database

```text
Database
- name
- owner_service
- classification
```

### RuntimeDependency

```text
RuntimeDependency
- source
- target
- type
- protocol
- calls
- p95_latency_ms
```

### Violation

```text
Violation
- id
- type
- source
- target
- severity
- risk_score
- reason
- recommendation
- evidence
```

### ScanResult

```text
ScanResult
- system_name
- generated_at
- summary
- violations[]
- missing_dependencies[]
- graph
```

---

## 15. Suggested Tech Stack

### Recommended MVP Stack

Use **Python** for fast implementation.

- Python 3.11+
- Typer for CLI
- Pydantic for validation
- PyYAML for YAML parsing
- Rich for terminal output
- Jinja2 for Markdown report templates
- pytest for tests

### Why Python

- Quick to build.
- Easy to parse YAML/JSON.
- Easy to demonstrate.
- Easy to extend later with FastAPI.
- Good fit for platform tooling.

### Optional Phase 2

- FastAPI
- SQLite/PostgreSQL
- React dashboard
- GitHub Actions integration

---

## 16. Suggested Repository Structure

```text
architecture-drift-detector/
  README.md
  SPEC.md
  pyproject.toml
  architecture_drift_detector/
    __init__.py
    cli.py
    models.py
    parser.py
    rules.py
    scorer.py
    detector.py
    reporter.py
    graph.py
  examples/
    architecture.yaml
    runtime_dependencies.json
  reports/
    drift-report.md
    drift-report.json
    dependency-graph.mmd
  tests/
    test_parser.py
    test_rules.py
    test_scorer.py
    test_detector.py
  docs/
    architecture.md
    rule-engine.md
    risk-scoring.md
    ci-integration.md
    future-roadmap.md
  .github/
    workflows/
      architecture-drift-check.yml
```

---

## 17. Core Components

### 17.1 Parser

Responsibilities:

- Load architecture YAML.
- Load runtime dependency JSON.
- Validate input schema.
- Convert files into internal models.

Main files:

```text
parser.py
models.py
```

---

### 17.2 Rule Engine

Responsibilities:

- Evaluate runtime dependencies against architecture contract.
- Produce violations.
- Keep individual rules testable.

Rules:

- UnexpectedDependencyRule
- ForbiddenDependencyRule
- CrossServiceDatabaseAccessRule
- TierViolationRule
- MissingObservedDependencyRule

Main file:

```text
rules.py
```

---

### 17.3 Risk Scorer

Responsibilities:

- Assign numeric score to each violation.
- Convert score to severity.
- Apply service tier and data classification adjustments.

Main file:

```text
scorer.py
```

---

### 17.4 Drift Detector

Responsibilities:

- Orchestrate parser, rules, scorer, and reporter.
- Produce final scan result.

Main file:

```text
detector.py
```

---

### 17.5 Reporter

Responsibilities:

- Generate terminal output.
- Generate Markdown report.
- Generate JSON report.

Main file:

```text
reporter.py
```

---

### 17.6 Graph Generator

Responsibilities:

- Generate Mermaid dependency graph.
- Mark violations with dotted or labeled edges.

Main file:

```text
graph.py
```

---

## 18. Testing Strategy

### Unit Tests

Test each rule independently.

Examples:

```text
test_cross_service_database_access_detected
test_allowed_dependency_not_flagged
test_forbidden_dependency_detected
test_missing_dependency_detected
test_risk_score_capped_at_100
```

### Integration Tests

Run the full detector using sample files.

```bash
pytest tests/
```

Expected results:

- 5 observed dependencies
- 3 high/critical violations
- 1 missing dependency

### CLI Test

Run:

```bash
architecture-drift-detector scan \
  --contract examples/architecture.yaml \
  --runtime examples/runtime_dependencies.json \
  --fail-on high
```

Expected:

- CLI exits with code `1`
- Report is generated
- Violations are printed

---

## 19. GitHub Action Integration

File: `.github/workflows/architecture-drift-check.yml`

```yaml
name: Architecture Drift Check

on:
  pull_request:
    paths:
      - "examples/**"
      - "architecture_drift_detector/**"

jobs:
  drift-check:
    runs-on: ubuntu-latest

    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.11"

      - name: Install dependencies
        run: pip install -e .

      - name: Run architecture drift detector
        run: |
          architecture-drift-detector scan \
            --contract examples/architecture.yaml \
            --runtime examples/runtime_dependencies.json \
            --output reports/drift-report.md \
            --json-output reports/drift-report.json \
            --graph-output reports/dependency-graph.mmd \
            --fail-on high
```

---

## 20. Demo Script

### Demo Scenario

A commerce platform has five services:

- checkout-service
- order-service
- payment-service
- inventory-service
- recommendation-service

The intended architecture allows checkout to call order and payment services. However, observed runtime dependencies reveal that:

1. checkout-service directly accesses inventory-db.
2. recommendation-service directly accesses orders-db.
3. inventory-service calls payment-service even though it is forbidden.

### Demo Steps

```bash
git clone <repo>
cd architecture-drift-detector
pip install -e .
architecture-drift-detector scan \
  --contract examples/architecture.yaml \
  --runtime examples/runtime_dependencies.json \
  --output reports/drift-report.md \
  --json-output reports/drift-report.json \
  --graph-output reports/dependency-graph.mmd \
  --fail-on high
```

### Expected Demo Output

```text
Architecture Drift Detector

System: commerce-platform
Observed Dependencies: 5
Violations: 3
Highest Risk: Critical

[CRITICAL] recommendation-service -> orders-db
Cross-service database access to confidential data.

[HIGH] checkout-service -> inventory-db
Service bypasses inventory-service ownership boundary.

[HIGH] inventory-service -> payment-service
Forbidden dependency detected.

CI Result: Failed because violations >= high were found.
```

---

## 21. README Positioning

The README should position this as a Staff-level platform engineering project.

Suggested opening:

```markdown
# Architecture Drift Detector

Architecture Drift Detector is a platform engineering tool that compares intended service architecture against observed runtime dependencies to detect architecture drift, hidden coupling, service-boundary violations, and production risk.

This project demonstrates how architecture can be treated as a living contract instead of a static diagram.
```

---

## 22. Staff-Level Signals to Emphasize

This project should emphasize:

1. **Architecture as Code**
   - Architecture is declared, versioned, reviewed, and tested.

2. **Production Reality**
   - Runtime behavior can differ from design intent.

3. **Governance Without Bottlenecks**
   - Teams get automated feedback instead of manual review gates.

4. **Risk-Based Enforcement**
   - Not every drift is equally dangerous.
   - CI should fail only for meaningful risk.

5. **Operational Readiness**
   - Drift can cause incidents, migration failures, and unclear ownership.

6. **Developer Experience**
   - Reports should explain why something is risky and how to fix it.

---

## 23. Future Enhancements

### Phase 2

- FastAPI service
- Web dashboard
- Scan history
- Service ownership dashboard
- REST API for scans

### Phase 3

- OpenTelemetry trace ingestion
- Kubernetes service discovery
- Istio/Envoy access log parser
- GitHub PR comment bot
- Slack notification integration

### Phase 4

- Embedding-based similarity for architecture violations
- AI-generated remediation suggestions
- Incident correlation
- Architecture decision record integration

---

## 24. Evaluation Criteria

This project is successful if it demonstrates:

- clean architecture
- strong data modeling
- meaningful rule engine design
- production-aware risk scoring
- clear CLI experience
- helpful reports
- strong documentation
- CI/CD integration
- Staff-level engineering judgment

---

## 25. Portfolio Narrative

This project can be described in interviews as:

> I built Architecture Drift Detector to demonstrate how platform teams can keep service architecture aligned with production reality. The tool defines architecture as code, compares it against observed runtime dependencies, detects hidden coupling and boundary violations, and produces risk-based reports that can run in CI. The main idea is to make architecture governance automated, explainable, and developer-friendly instead of relying on stale diagrams or manual reviews.