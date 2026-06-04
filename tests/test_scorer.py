from architecture_drift_detector.scorer import RiskScorer
from architecture_drift_detector.rules import RuleContext, run_rules
from architecture_drift_detector.parser import load_architecture_contract, load_runtime_dependencies
from pathlib import Path


def test_risk_score_capped_at_100() -> None:
    architecture = load_architecture_contract(Path("examples/architecture.yaml"))
    runtime = load_runtime_dependencies(Path("examples/runtime_dependencies.json"))
    scorer = RiskScorer()
    candidates, _ = run_rules(RuleContext(architecture=architecture, runtime=runtime))
    violation = next(candidate for candidate in candidates if candidate.source == "recommendation-service")
    scored = scorer.score_violation(violation, architecture, runtime)
    assert scored.risk_score == 100
    assert scored.severity == "critical"
