#!/usr/bin/env python3
"""Run the complete FAZ 0 verification without network or third-party tools."""

from __future__ import annotations

import ast
import compileall
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / "src"
TEST_ROOT = ROOT / "tests"
EXAMPLE_ROOT = ROOT / "examples"

FORBIDDEN_IMPORT_ROOTS = frozenset(
    {
        "ftplib",
        "http",
        "mavsdk",
        "paramiko",
        "pymavlink",
        "requests",
        "socket",
        "subprocess",
        "telnetlib",
        "urllib",
    }
)
FORBIDDEN_CALLS = frozenset({"eval", "exec", "__import__"})


def verify_ast_boundaries() -> None:
    failures: list[str] = []
    for path in sorted(SOURCE_ROOT.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                roots = {
                    alias.name.partition(".")[0]
                    for alias in node.names
                }
                forbidden = roots & FORBIDDEN_IMPORT_ROOTS
                if forbidden:
                    failures.append(
                        f"{path.relative_to(ROOT)} imports {sorted(forbidden)}"
                    )
            elif isinstance(node, ast.ImportFrom):
                root = (node.module or "").partition(".")[0]
                if root in FORBIDDEN_IMPORT_ROOTS:
                    failures.append(
                        f"{path.relative_to(ROOT)} imports {root}"
                    )
            elif (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id in FORBIDDEN_CALLS
            ):
                failures.append(
                    f"{path.relative_to(ROOT)} calls {node.func.id}"
                )
    if failures:
        raise RuntimeError(
            "forbidden runtime boundary found:\n" + "\n".join(failures)
        )


def run_tests() -> unittest.result.TestResult:
    suite = unittest.defaultTestLoader.discover(str(TEST_ROOT))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful():
        raise RuntimeError("unit test regression failed")
    return result


def main() -> int:
    sys.path.insert(0, str(SOURCE_ROOT))

    if not compileall.compile_dir(
        str(SOURCE_ROOT),
        quiet=1,
    ):
        raise RuntimeError("source compile failed")
    if not compileall.compile_dir(
        str(TEST_ROOT),
        quiet=1,
    ):
        raise RuntimeError("test compile failed")
    if not compileall.compile_dir(
        str(EXAMPLE_ROOT),
        quiet=1,
    ):
        raise RuntimeError("example compile failed")

    verify_ast_boundaries()
    result = run_tests()

    import ayzers_target_tracking  # noqa: F401

    print(
        "AYZERS_FAZ0_VERIFY_PASS",
        f"tests={result.testsRun}",
        "compile=PASS",
        "ast_boundary=PASS",
        "import=PASS",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
