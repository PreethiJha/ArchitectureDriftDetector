# Contributing

## Local workflow

```bash
python3 -m pip install -e .
python3 -m pytest -q
python3 -m architecture_drift_detector scan \
  --contract examples/architecture.yaml \
  --runtime examples/runtime_dependencies.json \
  --fail-on high
```

## Suggested checks

- Keep changes small and testable.
- Update or add tests for behavioral changes.
- Regenerate report artifacts when scan output changes.
- Keep the docs aligned with the code.

