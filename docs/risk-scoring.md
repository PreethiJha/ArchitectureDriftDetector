# Risk Scoring

Each violation receives a numeric risk score from 0 to 100.

## Base Scores

- Missing observed dependency: 10
- Unexpected dependency: 40
- Tier violation: 50
- Forbidden dependency: 70
- Cross-service database access: 80
- Restricted data boundary violation: 95

## Adjustments

- Add 10 if the source service is critical.
- Add 10 if the target service or owning database service is critical.
- Add 15 if the target database is classified as restricted.
- Add 5 if `p95_latency_ms` is greater than 250.
- Add 5 if `calls` is greater than 10,000.

## Severity Bands

- `0-24` -> low
- `25-49` -> medium
- `50-79` -> high
- `80-100` -> critical

## Notes

- Scores are capped at 100.
- The scorer is deterministic so it can be tested with fixture data.

