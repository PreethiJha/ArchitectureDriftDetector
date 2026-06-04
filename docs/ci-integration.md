# CI Integration

Architecture Drift Detector is designed to run in pull request checks.

## Recommended Command

```bash
architecture-drift-detector scan \
  --contract examples/architecture.yaml \
  --runtime examples/runtime_dependencies.json \
  --output reports/drift-report.md \
  --json-output reports/drift-report.json \
  --graph-output reports/dependency-graph.mmd \
  --fail-on high
```

## Exit Codes

- `0` - scan succeeded and no violations exceeded the threshold
- `1` - a violation met or exceeded the threshold
- `2` - invalid input
- `3` - runtime error

## GitHub Actions

The repository includes `.github/workflows/architecture-drift-check.yml` as a ready-to-use example. It installs the package and runs the scan on pull requests touching architecture or detector code.

