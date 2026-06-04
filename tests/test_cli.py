from pathlib import Path

from typer.testing import CliRunner

from architecture_drift_detector.cli import app


def test_cli_exits_with_failure_for_high_violations(tmp_path: Path) -> None:
    runner = CliRunner()
    result = runner.invoke(
        app,
        [
            "scan",
            "--contract",
            "examples/architecture.yaml",
            "--runtime",
            "examples/runtime_dependencies.json",
            "--output",
            str(tmp_path / "drift-report.md"),
            "--json-output",
            str(tmp_path / "drift-report.json"),
            "--graph-output",
            str(tmp_path / "dependency-graph.mmd"),
            "--fail-on",
            "high",
        ],
    )
    assert result.exit_code == 1
    assert (tmp_path / "drift-report.md").exists()
    assert (tmp_path / "drift-report.json").exists()
    assert (tmp_path / "dependency-graph.mmd").exists()

