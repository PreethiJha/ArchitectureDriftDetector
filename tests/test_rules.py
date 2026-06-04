from pathlib import Path

from architecture_drift_detector.detector import DriftDetector
from architecture_drift_detector.parser import load_architecture_contract, load_runtime_dependencies


def test_detects_expected_sample_violations() -> None:
    architecture = load_architecture_contract(Path("examples/architecture.yaml"))
    runtime = load_runtime_dependencies(Path("examples/runtime_dependencies.json"))
    result = DriftDetector().scan(architecture, runtime, include_missing=True)

    assert result.summary.total_observed_dependencies == 5
    assert result.summary.total_violations == 3
    assert result.summary.total_missing_dependencies == 6

    violation_types = {violation.type for violation in result.violations}
    assert violation_types == {
        "restricted_data_boundary_violation",
        "cross_service_database_access",
        "forbidden_dependency",
    }
