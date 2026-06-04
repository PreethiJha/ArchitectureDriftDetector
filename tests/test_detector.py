from pathlib import Path

from architecture_drift_detector.detector import DriftDetector
from architecture_drift_detector.parser import load_architecture_contract, load_runtime_dependencies


def test_detector_generates_mermaid_graph() -> None:
    architecture = load_architecture_contract(Path("examples/architecture.yaml"))
    runtime = load_runtime_dependencies(Path("examples/runtime_dependencies.json"))
    result = DriftDetector().scan(architecture, runtime, include_missing=False)

    assert "graph TD" in result.graph
    assert "checkout-service -. violation .-> inventory-db" in result.graph
    assert result.summary.highest_risk == "critical"

