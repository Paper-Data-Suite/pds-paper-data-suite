"""Source-only admission checks for the installed #22 witness."""

from __future__ import annotations

from scripts.issue22_installed_acceptance import _CHILD, CASES


def test_issue22_child_compiles_and_uses_unique_fixed_cases() -> None:
    compile(_CHILD, "<issue22-installed-child>", "exec")
    assert len(CASES) == len(set(CASES)) == 9
    for name in CASES:
        assert _CHILD.count(f'start("{name}")') == 1
        assert _CHILD.count(f'done("{name}")') == 1
    assert 'invoke_module_readiness' not in _CHILD
    assert 'PDS_ATTENTION_WHEELHOUSE' in _CHILD
    assert 'PDS22_RECEIPT=' in _CHILD
