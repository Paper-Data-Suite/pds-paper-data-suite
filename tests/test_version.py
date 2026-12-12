from __future__ import annotations

import ast
import importlib.metadata
from pathlib import Path

from paper_data_suite import __version__

EXPECTED_VERSION = "0.2.0"


def _repository_root() -> Path:
    return Path(__file__).resolve().parents[1]


def test_public_version_is_release_version() -> None:
    assert __version__ == EXPECTED_VERSION


def test_installed_distribution_version_matches_package() -> None:
    assert importlib.metadata.version("paper-data-suite") == __version__


def test_pyproject_uses_package_version_as_dynamic_source() -> None:
    pyproject = (_repository_root() / "pyproject.toml").read_text(
        encoding="utf-8"
    )
    assert 'dynamic = ["version"]' in pyproject
    assert (
        'version = { attr = "paper_data_suite._version.__version__" }'
        in pyproject
    )


def test_production_version_literal_has_one_authoritative_source() -> None:
    package_root = _repository_root() / "paper_data_suite"
    matches: list[Path] = []

    for path in package_root.glob("*.py"):
        syntax = ast.parse(path.read_text(encoding="utf-8"))
        historical_versions: set[ast.AST] = set()
        if path.name == "evergreen_local_registry.py":
            # Component versions are not Suite version declarations.
            # Exempt only the historical_version argument of these two
            # explicitly known component records, not the entire file.
            for node in ast.walk(syntax):
                if (
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Name)
                    and node.func.id == "ApprovedComponent"
                    and len(node.args) >= 5
                    and isinstance(node.args[0], ast.Constant)
                    and node.args[0].value in ("concord", "vitrine")
                    and isinstance(node.args[4], ast.Constant)
                    and node.args[4].value == "0.2.0"
                ):
                    historical_versions.add(node.args[4])
            assert len(historical_versions) == 2
        elif path.name == "module_attention_installed_custody.py":
            # Exempt only the explicitly identified Portia release version.
            # Other Suite-version literals in this file remain prohibited.
            for node in syntax.body:
                if (
                    isinstance(node, ast.AnnAssign)
                    and isinstance(node.target, ast.Name)
                    and node.target.id == "_PINS"
                    and isinstance(node.value, ast.Dict)
                ):
                    for key, value in zip(node.value.keys, node.value.values):
                        if (
                            isinstance(key, ast.Constant)
                            and key.value == "portia"
                            and isinstance(value, ast.Tuple)
                            and len(value.elts) == 6
                            and isinstance(value.elts[0], ast.Constant)
                            and value.elts[0].value == "pds-portia"
                            and isinstance(value.elts[1], ast.Constant)
                            and value.elts[1].value == "0.2.0"
                            and isinstance(value.elts[2], ast.Constant)
                            and value.elts[2].value
                            == "pds_portia-0.2.0-py3-none-any.whl"
                        ):
                            historical_versions.add(value.elts[1])
            assert len(historical_versions) == 1
        if any(
            isinstance(node, ast.Constant)
            and node.value == EXPECTED_VERSION
            and node not in historical_versions
            for node in ast.walk(syntax)
        ):
            matches.append(path)

    assert matches == [package_root / "_version.py"]
