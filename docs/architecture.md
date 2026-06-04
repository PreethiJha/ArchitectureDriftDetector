# Architecture

Architecture Drift Detector is organized as a small, testable CLI application with clear separation between parsing, rule evaluation, scoring, reporting, and graph generation.

## Flow

1. Parse the intended architecture from `architecture.yaml`.
2. Parse observed runtime dependencies from `runtime_dependencies.json`.
3. Evaluate each rule independently.
4. Score each violation and classify severity.
5. Generate terminal, Markdown, JSON, and Mermaid outputs.

## Module Boundaries

- `parser.py` validates and loads external inputs.
- `models.py` defines the data model used across the system.
- `rules.py` contains the rule engine and individual drift rules.
- `scorer.py` converts rule findings into numeric risk and severity.
- `detector.py` orchestrates the full scan.
- `reporter.py` formats outputs for humans and CI.
- `graph.py` generates Mermaid dependency graphs.
- `cli.py` exposes the `scan` command.

## Design Principles

- Keep each rule independently testable.
- Keep the runtime scan deterministic.
- Fail CI only for meaningful risk.
- Prefer explicit contract validation over silent coercion.

