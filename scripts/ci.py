#!/usr/bin/env python3
"""
CI Automation Script for ERP V2 Postgres.
Provides docs-check and version-check tasks.
"""

import re
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent

REQUIRED_DOCS = [
    "README.md",
    "ARCHITECTURE.md",
    "ROADMAP.md",
    "CHANGELOG.md",
    "pyproject.toml",
]

DOC_STATUS_ENUMS: dict[str, set[str]] = {
    "adr": {"Proposed", "Accepted", "Deprecated", "Superseded"},
    "rfc": {"Proposed", "Accepted", "Superseded", "Rejected"},
    "prd": {"Draft", "Review", "Accepted", "In Progress", "Released"},
}

STATUS_LINE_RE = re.compile(
    r"^\s*(?:[-*]\s*)?(?:\*\*)?状态[：:](?:\*\*)?\s*([A-Za-z][A-Za-z ]*?)\s*$",
    re.MULTILINE,
)


def check_version(root_dir: Path = ROOT_DIR) -> bool:
    """Validate project version consistency in pyproject.toml."""
    pyproject_path = root_dir / "pyproject.toml"
    if not pyproject_path.exists():
        print("❌ Error: pyproject.toml not found.", file=sys.stderr)
        return False

    content = pyproject_path.read_text(encoding="utf-8")
    match = re.search(r'^version\s*=\s*"([^"]+)"', content, re.MULTILINE)
    if not match:
        print("❌ Error: version tag missing in pyproject.toml.", file=sys.stderr)
        return False

    version = match.group(1)
    # Check valid semver pattern (e.g. 0.1.0, 1.2.3-alpha)
    if not re.match(r"^\d+\.\d+\.\d+(?:-[\w.]+)?$", version):
        print(f"❌ Error: invalid semver format '{version}'.", file=sys.stderr)
        return False

    print(f"✅ Version check passed: pyproject.toml version = {version}")
    return True


def check_governance_doc_statuses(root_dir: Path = ROOT_DIR) -> list[str]:
    """Validate status metadata headers for ADR/RFC/PRD markdown documents."""
    errors: list[str] = []
    docs_dir = root_dir / "docs"
    if not docs_dir.exists():
        return errors

    for doc_type, allowed_statuses in DOC_STATUS_ENUMS.items():
        type_dir = docs_dir / doc_type
        if not type_dir.exists():
            continue
        for md_file in sorted(type_dir.glob("*.md")):
            if md_file.name.lower() == "readme.md":
                continue
            header = "\n".join(md_file.read_text(encoding="utf-8").splitlines()[:20])
            match = STATUS_LINE_RE.search(header)
            rel_path = md_file.relative_to(root_dir).as_posix()
            if not match:
                errors.append(f"{rel_path}: missing '状态：...' metadata header in first 20 lines")
                continue
            status = match.group(1).strip()
            if status not in allowed_statuses:
                allowed = ", ".join(sorted(allowed_statuses))
                errors.append(f"{rel_path}: invalid {doc_type.upper()} status '{status}' (allowed: {allowed})")

    return errors


def check_docs(root_dir: Path = ROOT_DIR) -> bool:
    """Validate existence of mandatory governance docs and ADR/RFC/PRD status headers."""
    missing = []
    for doc in REQUIRED_DOCS:
        doc_path = root_dir / doc
        if not doc_path.exists() or doc_path.stat().st_size == 0:
            missing.append(doc)

    if missing:
        print(f"❌ Error: missing or empty required docs: {', '.join(missing)}", file=sys.stderr)
        return False

    status_errors = check_governance_doc_statuses(root_dir)
    if status_errors:
        for err in status_errors:
            print(f"❌ Error: {err}", file=sys.stderr)
        return False

    print(f"✅ Docs check passed: all {len(REQUIRED_DOCS)} mandatory governance documents exist.")
    return True


def main():
    if len(sys.argv) < 2:
        print("Usage: python scripts/ci.py [docs-check|version-check]")
        sys.exit(1)

    command = sys.argv[1]
    if command == "version-check":
        success = check_version()
    elif command == "docs-check":
        success = check_docs()
    else:
        print(f"❌ Unknown command: {command}", file=sys.stderr)
        print("Available commands: docs-check, version-check")
        success = False

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
