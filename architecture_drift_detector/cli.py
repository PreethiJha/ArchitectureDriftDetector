"""Typer-based CLI for running architecture drift scans."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import typer
from rich.console import Console

from .detector import DriftDetector
from .exceptions import ArchitectureInputError
from .parser import load_architecture_contract, load_runtime_dependencies
from .reporter import Reporter

app = typer.Typer(add_completion=False, help="Detect drift between intended architecture and observed runtime dependencies.")

_SEVERITY_ORDER = {"low": 1, "medium": 2, "high": 3, "critical": 4}


def _ensure_parent(path: str | Path | None) -> Path | None:
    """Create parent directories for an output path if needed."""

    if path is None:
        return None
    resolved = Path(path)
    resolved.parent.mkdir(parents=True, exist_ok=True)
    return resolved


@app.callback(invoke_without_command=False)
def cli() -> None:
    """Architecture drift detector CLI."""


@app.command()
def scan(
    contract: Path = typer.Option(..., exists=True, readable=True, help="Path to architecture YAML."),
    runtime: Path = typer.Option(..., exists=True, readable=True, help="Path to runtime dependencies JSON."),
    output: Optional[Path] = typer.Option(None, help="Path to write the Markdown report."),
    json_output: Optional[Path] = typer.Option(None, help="Path to write the JSON report."),
    graph_output: Optional[Path] = typer.Option(None, help="Path to write the Mermaid graph."),
    fail_on: str = typer.Option("high", help="Fail the command on low, medium, high, or critical violations."),
    include_missing: bool = typer.Option(False, help="Include missing observed dependencies in the report."),
    verbose: bool = typer.Option(False, help="Print detailed output."),
) -> None:
    """Run a drift scan and write requested artifacts."""

    console = Console()
    reporter = Reporter(console=console)
    detector = DriftDetector()

    try:
        architecture = load_architecture_contract(contract)
        runtime_data = load_runtime_dependencies(runtime)
        result = detector.scan(architecture, runtime_data, include_missing=include_missing)
    except ArchitectureInputError as exc:
        console.print(f"[red]Invalid input:[/red] {exc}")
        raise typer.Exit(code=2) from exc
    except Exception as exc:  # pragma: no cover - defensive catch for CLI stability
        console.print(f"[red]Runtime error:[/red] {exc}")
        raise typer.Exit(code=3) from exc

    reporter.print_terminal_report(result)

    if verbose:
        console.print()
        console.print("[bold]Detailed Evaluation[/bold]")
        for violation in result.violations:
            console.print(f"- {violation.id}: {violation.type} ({violation.risk_score})")
        for missing in result.missing_dependencies:
            console.print(f"- missing {missing.source} -> {missing.target}: {missing.risk_score}")

    if output is not None:
        output = _ensure_parent(output)
        assert output is not None
        reporter.write_output(output, reporter.markdown(result))
    if json_output is not None:
        json_output = _ensure_parent(json_output)
        assert json_output is not None
        reporter.write_output(json_output, reporter.json(result))
    if graph_output is not None:
        graph_output = _ensure_parent(graph_output)
        assert graph_output is not None
        reporter.write_output(graph_output, result.graph)

    threshold = _SEVERITY_ORDER.get(fail_on.lower())
    if threshold is None:
        console.print("[red]Invalid input:[/red] --fail-on must be one of: low, medium, high, critical")
        raise typer.Exit(code=2)

    # CI should fail as soon as any violation meets the requested threshold.
    highest = max((_SEVERITY_ORDER[violation.severity] for violation in result.violations), default=0)
    if highest >= threshold:
        raise typer.Exit(code=1)
    raise typer.Exit(code=0)


def main() -> None:
    """Console entrypoint used by `python -m architecture_drift_detector`."""

    app()
