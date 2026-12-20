"""Validate Project MAYA's canonical product-context files.

This guard prevents product work from silently drifting away from the approved
Specification V3 trusted-runtime scope. It intentionally checks stable anchor text
rather than exact file hashes so normal editorial improvements remain possible.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class RequiredFile:
    path: str
    anchors: tuple[str, ...]


REQUIRED_FILES = (
    RequiredFile(
        path="AGENTS.md",
        anchors=(
            "docs/product/project-maya-product-specification-v3.md",
            "If implementation instructions conflict with the product specification",
            "Trusted-runtime limitation:",
            "Do not create fake runtimes, duplicate plugin registries",
            "Production activation remains blocked.",
            "R0 completion does not authorize R1 execution.",
            "Do not use an ambiguous `metabase.db_path`.",
            "compromised Hermes, dependencies or same-user code",
        ),
    ),
    RequiredFile(
        path="PROJECT_MAYA.md",
        anchors=(
            "docs/product/project-maya-product-specification-v3.md",
            "Maya Standard",
            "Maya Enterprise",
            "Trusted-runtime limitation:",
            "Production activation remains blocked.",
            "Key-value `read` and `write` methods are not the canonical memory contract.",
            "No real inference, customer-data use, rebuild or release follows automatically.",
            "compromised Hermes, dependencies or same-user code",
        ),
    ),
    RequiredFile(
        path="docs/product/project-maya-product-specification-v3.md",
        anchors=(
            "**Version:** 3 - Trusted-Runtime Standard",
            "**Status:** Approved product scope and release contract",
            "Core execution runtime:** Hermes Agent",
            "Trusted-runtime limitation:",
            "compromised Hermes, dependencies or same-user code",
            "Local audit is not tamper-proof",
            "Production activation remains blocked.",
            "## 10. Release Gates And Current Authorization",
            "## 11. V2 Requirement Disposition",
            "## 12. Stop Rule",
        ),
    ),
    RequiredFile(
        path="docs/product/maya-trusted-runtime-scope-and-release-plan.md",
        anchors=(
            "scope and release plan approved on 2026-12-11",
            "project-maya-product-specification-v3.md",
            "### R0:", "### R1:", "### R2:", "### R3:", "### R4:", "### R5:",
            "## 5. Trusted-Runtime Limitations",
        ),
    ),
    RequiredFile(
        path="docs/product/project-maya-product-specification-v2.md",
        anchors=("## Superseded By V3", "Historical specification, not current implementation instructions."),
    ),
)


def validate(root: Path) -> list[str]:
    errors: list[str] = []
    for required in REQUIRED_FILES:
        path = root / required.path
        if not path.is_file():
            errors.append(f"missing required product-context file: {required.path}")
            continue

        text = path.read_text(encoding="utf-8")
        for anchor in required.anchors:
            if anchor not in text:
                errors.append(
                    f"{required.path} is missing required V3 context anchor: {anchor!r}"
                )
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate Project MAYA product-context files."
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path.cwd(),
        help="Repository root. Defaults to the current directory.",
    )
    args = parser.parse_args(argv)

    errors = validate(args.root)
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        return 1

    print("Project MAYA product context is present and aligned with V3 trusted-runtime anchors.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
