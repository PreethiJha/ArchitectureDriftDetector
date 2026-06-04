# Agent README

This repository contains the MVP for Architecture Drift Detector.

## Build notes

- Python 3.11+.
- CLI entrypoint: `architecture-drift-detector scan`.
- Core package: `architecture_drift_detector/`.
- Tests: `pytest`.

## Implementation priorities

1. Keep parsing strict and predictable.
2. Keep rules independently testable.
3. Keep scoring deterministic.
4. Keep reports human-readable and CI-friendly.

