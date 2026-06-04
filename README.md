# Architecture Drift Detector

Architecture Drift Detector is a platform engineering tool that compares intended service architecture against observed runtime dependencies to detect architecture drift, hidden coupling, service-boundary violations, and production risk.

This project treats architecture as a living contract instead of a static diagram.

## What it does

- Parses an architecture contract in YAML.
- Parses observed runtime dependencies in JSON.
- Detects unexpected dependencies, forbidden dependencies, cross-service database access, tier violations, and missing observed dependencies.
- Scores risk from 0 to 100 and converts that score into severity bands.
- Generates terminal, Markdown, JSON, and Mermaid graph outputs.
- Exits with a CI-friendly status code.

## Quick start

```bash
pip install -e .
architecture-drift-detector scan \
  --contract examples/architecture.yaml \
  --runtime examples/runtime_dependencies.json \
  --output reports/drift-report.md \
  --json-output reports/drift-report.json \
  --graph-output reports/dependency-graph.mmd \
  --fail-on high
```

## Repository layout

- `architecture_drift_detector/` - CLI, models, rules, scoring, reporting, and graph generation.
- `examples/` - Sample contract and runtime dependency inputs.
- `docs/` - Design notes, rule engine details, CI guidance, and roadmap.
- `reports/` - Generated output artifacts.
- `tests/` - Parser, rule, scorer, detector, and CLI tests.

## Documentation

- [`docs/architecture.md`](docs/architecture.md)
- [`docs/rule-engine.md`](docs/rule-engine.md)
- [`docs/risk-scoring.md`](docs/risk-scoring.md)
- [`docs/ci-integration.md`](docs/ci-integration.md)
- [`docs/future-roadmap.md`](docs/future-roadmap.md)

## Exit codes

- `0` - No violations above the fail threshold.
- `1` - Violations at or above the fail threshold.
- `2` - Invalid input.
- `3` - Runtime error.
