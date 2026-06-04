from pathlib import Path

from architecture_drift_detector.parser import load_architecture_contract, load_runtime_dependencies


def test_load_sample_architecture() -> None:
    contract = load_architecture_contract(Path("examples/architecture.yaml"))
    assert contract.system.name == "commerce-platform"
    assert "checkout-service" in contract.services
    assert contract.databases["payment-db"].classification == "restricted"


def test_load_sample_runtime() -> None:
    runtime = load_runtime_dependencies(Path("examples/runtime_dependencies.json"))
    assert runtime.window == "24h"
    assert len(runtime.dependencies) == 5
    assert runtime.dependencies[0].source == "checkout-service"

