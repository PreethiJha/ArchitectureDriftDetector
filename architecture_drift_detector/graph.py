"""Mermaid graph generation for scan results."""

from __future__ import annotations

from .models import ArchitectureContract, RuntimeDependencyFile


def generate_mermaid_graph(
    architecture: ArchitectureContract,
    runtime: RuntimeDependencyFile,
    violation_pairs: set[tuple[str, str]],
) -> str:
    """Render observed dependencies as a Mermaid graph.

    The `architecture` argument is kept so the generator can be extended later
    to include service nodes or ownership subgraphs without changing the call
    signature.
    """

    lines = ["graph TD"]
    for dependency in runtime.dependencies:
        edge = f"  {dependency.source} --> {dependency.target}"
        if (dependency.source, dependency.target) in violation_pairs:
            edge = f"  {dependency.source} -. violation .-> {dependency.target}"
        lines.append(edge)
    return "\n".join(lines)
