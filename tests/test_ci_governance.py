from pathlib import Path

from scripts.ci import REQUIRED_DOCS, check_docs, check_governance_doc_statuses, check_version


def _seed_required_docs(root: Path) -> None:
    for doc in REQUIRED_DOCS:
        path = root / doc
        if doc == "pyproject.toml":
            path.write_text('[project]\nname = "demo"\nversion = "0.1.0"\n', encoding="utf-8")
        else:
            path.write_text("# Doc\n", encoding="utf-8")


def test_check_version_valid(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text('[project]\nversion = "1.2.3-rc.1"\n', encoding="utf-8")
    assert check_version(tmp_path) is True


def test_check_version_invalid(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text('[project]\nversion = "v1.2"\n', encoding="utf-8")
    assert check_version(tmp_path) is False


def test_check_docs_passes_with_valid_governance_statuses(tmp_path: Path) -> None:
    _seed_required_docs(tmp_path)
    (tmp_path / "docs" / "adr").mkdir(parents=True)
    (tmp_path / "docs" / "rfc").mkdir(parents=True)
    (tmp_path / "docs" / "prd").mkdir(parents=True)

    (tmp_path / "docs" / "adr" / "001-db.md").write_text(
        "# ADR-001\n\n* **状态：** Accepted\n",
        encoding="utf-8",
    )
    (tmp_path / "docs" / "rfc" / "001-cache.md").write_text(
        "# RFC-001\n\n- 状态：Proposed\n",
        encoding="utf-8",
    )
    (tmp_path / "docs" / "prd" / "001-erp.md").write_text(
        "# PRD-001\n\n状态：In Progress\n",
        encoding="utf-8",
    )

    assert check_governance_doc_statuses(tmp_path) == []
    assert check_docs(tmp_path) is True


def test_check_docs_rejects_missing_or_invalid_status(tmp_path: Path) -> None:
    _seed_required_docs(tmp_path)
    (tmp_path / "docs" / "adr").mkdir(parents=True)
    (tmp_path / "docs" / "prd").mkdir(parents=True)

    (tmp_path / "docs" / "adr" / "001-bad.md").write_text(
        "# ADR-001\n\n* **状态：** Draft\n",
        encoding="utf-8",
    )
    (tmp_path / "docs" / "prd" / "001-missing.md").write_text(
        "# PRD-001\n\n没有状态头。\n",
        encoding="utf-8",
    )

    errors = check_governance_doc_statuses(tmp_path)
    assert len(errors) == 2
    assert any("invalid ADR status 'Draft'" in e for e in errors)
    assert any("missing '状态：...'" in e for e in errors)
    assert check_docs(tmp_path) is False
