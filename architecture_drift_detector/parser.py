from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError

from .exceptions import ArchitectureInputError
from .models import ArchitectureContract, RuntimeDependencyFile


def _load_yaml(path: Path) -> dict[str, Any]:
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ArchitectureInputError(f"unable to read YAML file '{path}': {exc}") from exc
    try:
        loaded = yaml.safe_load(raw)
    except yaml.YAMLError as exc:
        raise ArchitectureInputError(f"invalid YAML in '{path}': {exc}") from exc
    if not isinstance(loaded, dict):
        raise ArchitectureInputError(f"YAML file '{path}' must contain a mapping at the top level")
    return loaded


def _load_json(path: Path) -> dict[str, Any]:
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ArchitectureInputError(f"unable to read JSON file '{path}': {exc}") from exc
    try:
        loaded = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ArchitectureInputError(f"invalid JSON in '{path}': {exc}") from exc
    if not isinstance(loaded, dict):
        raise ArchitectureInputError(f"JSON file '{path}' must contain an object at the top level")
    return loaded


def load_architecture_contract(path: str | Path) -> ArchitectureContract:
    path = Path(path)
    payload = _load_yaml(path)
    try:
        return ArchitectureContract.model_validate(payload)
    except (ValidationError, ValueError, TypeError) as exc:
        raise ArchitectureInputError(f"invalid architecture contract '{path}': {exc}") from exc


def load_runtime_dependencies(path: str | Path) -> RuntimeDependencyFile:
    path = Path(path)
    payload = _load_json(path)
    try:
        return RuntimeDependencyFile.model_validate(payload)
    except (ValidationError, ValueError, TypeError) as exc:
        raise ArchitectureInputError(f"invalid runtime dependency file '{path}': {exc}") from exc

