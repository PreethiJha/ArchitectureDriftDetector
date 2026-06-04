"""Formatting helpers for terminal, Markdown, and JSON reports."""

from __future__ import annotations

import json
from pathlib import Path

from jinja2 import Template
from rich.console import Console
from rich.table import Table

from .models import ScanResult

MARKDOWN_TEMPLATE = Template(
    """# Architecture Drift Report

System: {{ result.system_name }}  
Generated At: {{ result.generated_at }}  
Runtime Window: {{ result.runtime_window }}

## Summary

Total Observed Dependencies: {{ result.summary.total_observed_dependencies }}  
Total Violations: {{ result.summary.total_violations }}  
Missing Observed Dependencies: {{ result.summary.total_missing_dependencies }}

| Risk | Count |
|---|---:|
| Critical | {{ result.summary.severity_counts.critical }} |
| High | {{ result.summary.severity_counts.high }} |
| Medium | {{ result.summary.severity_counts.medium }} |
| Low | {{ result.summary.severity_counts.low }} |

## Violations
{% if result.violations %}
{% for violation in result.violations %}
### {{ loop.index }}. {{ violation.type | replace('_', ' ') | title }}

**Source:** {{ violation.source }}  
**Target:** {{ violation.target }}  
**Risk:** {{ violation.severity | title }}  
**Score:** {{ violation.risk_score }}  

{{ violation.reason }}

**Recommended remediation:**  
{{ violation.recommendation }}

---
{% endfor %}
{% else %}
No violations found.
{% endif %}

{% if result.missing_dependencies %}
## Missing Observed Dependencies

{% for missing in result.missing_dependencies %}
### {{ loop.index }}. {{ missing.source }} -> {{ missing.target }}

**Risk:** {{ missing.severity | title }}  
**Score:** {{ missing.risk_score }}  

{{ missing.reason }}

**Recommended remediation:**  
{{ missing.recommendation }}

---
{% endfor %}
{% endif %}

## Mermaid Dependency Graph

```mermaid
{{ result.graph }}
```
"""
)


class Reporter:
    """Render a scan result into the supported output formats."""

    def __init__(self, console: Console | None = None) -> None:
        self.console = console or Console()

    def print_terminal_report(self, result: ScanResult) -> None:
        """Print a concise human-readable summary to the terminal."""

        self.console.print("[bold]Architecture Drift Detector[/bold]")
        self.console.print(f"System: {result.system_name}")
        self.console.print(f"Observed Dependencies: {result.summary.total_observed_dependencies}")
        self.console.print(f"Violations: {result.summary.total_violations}")
        self.console.print(f"Highest Risk: {result.summary.highest_risk.title()}")

        if result.violations:
            table = Table(show_header=True, header_style="bold")
            table.add_column("Severity")
            table.add_column("Source")
            table.add_column("Target")
            table.add_column("Score", justify="right")
            table.add_column("Reason")
            for violation in result.violations:
                table.add_row(
                    violation.severity.upper(),
                    violation.source,
                    violation.target,
                    str(violation.risk_score),
                    violation.reason,
                )
            self.console.print(table)
        if result.missing_dependencies:
            self.console.print()
            self.console.print("[bold]Missing Observed Dependencies[/bold]")
            for missing in result.missing_dependencies:
                self.console.print(f"- {missing.source} -> {missing.target} ({missing.severity}, {missing.risk_score})")

    def markdown(self, result: ScanResult) -> str:
        """Render the full report as Markdown."""

        return MARKDOWN_TEMPLATE.render(result=result)

    def json(self, result: ScanResult) -> str:
        """Render the full report as formatted JSON."""

        return json.dumps(result.model_dump(mode="json"), indent=2, sort_keys=True)

    def write_output(self, path: Path, content: str) -> None:
        """Create parent directories and write an output artifact."""

        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
