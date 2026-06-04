from __future__ import annotations

from .models import ArchitectureContract, RuntimeDependencyFile


def generate_mermaid_graph(
    architecture: ArchitectureContract,
    runtime: RuntimeDependencyFile,
    violation_pairs: set[tuple[str, str]],
) -> str:
    lines = ["graph TD"]
    for dependency in runtime.dependencies:
        edge = f"  {dependency.source} --> {dependency.target}"
        if (dependency.source, dependency.target) in violation_pairs:
            edge = f"  {dependency.source} -. violation .-> {dependency.target}"
        lines.append(edge)
    return "\n".join(lines)

