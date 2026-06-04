# Rule Engine

The rule engine compares observed dependencies against the intended architecture contract.

## Rules

### Unexpected Dependency

An observed dependency is unexpected when the target is not listed in the source service's `allowed_dependencies`.

### Forbidden Dependency

An observed dependency is forbidden when the target is listed in the source service's `forbidden_dependencies`.

### Cross-Service Database Access

A database access becomes a violation when the database is not owned by the calling service.

If the accessed database is classified as `confidential` or `restricted`, the rule is treated as a stronger boundary violation.

### Tier Violation

If a lower-tier service calls a higher-tier service, the dependency is flagged when the global tier rule is enabled.

### Missing Observed Dependency

If a declared allowed dependency is not present in the runtime sample window, the tool records it as a low-risk missing dependency.

## Implementation Notes

- Rules return structured candidates instead of final report objects.
- The detector deduplicates overlapping findings by source and target before scoring.
- That keeps the report focused on the highest-risk interpretation of a single dependency pair.

