"""Unit tests for ``text2cad data download`` (no network access)."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from typer.testing import CliRunner

from text2cad import cli
from text2cad.data import download

FAKE_SHA = "a" * 40


@pytest.fixture
def fake_hub(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, Any]]:
    """Replace the Hub API and the downloader; return the recorded download calls."""
    calls: list[dict[str, Any]] = []

    class FakeApi:
        def __init__(self, token: str | None = None) -> None:
            self.token = token

        def dataset_info(self, repo_id: str, revision: str) -> SimpleNamespace:
            return SimpleNamespace(sha=FAKE_SHA)

    def fake_snapshot_download(**kwargs: Any) -> str:
        calls.append(kwargs)
        return str(kwargs["local_dir"])

    monkeypatch.setattr(download, "HfApi", FakeApi)
    monkeypatch.setattr(download, "snapshot_download", fake_snapshot_download)
    return calls


def test_files_for_version_selects_only_text_and_sequences() -> None:
    assert download.files_for_version("v1.1") == [
        "text2cad_v1.1/text2cad_v1.1.csv",
        "text2cad_v1.1/train_test_val.json",
        "cad_seq.zip",
    ]


def test_download_pins_resolved_commit_and_writes_manifest(
    tmp_path: Path, fake_hub: list[dict[str, Any]]
) -> None:
    result = download.download_dataset(tmp_path, version="v1.0", revision="main", token="t")

    (call,) = fake_hub
    assert call["revision"] == FAKE_SHA
    assert call["repo_type"] == "dataset"
    assert call["allow_patterns"] == download.files_for_version("v1.0")
    assert call["token"] == "t"

    manifest = json.loads((tmp_path / download.MANIFEST_NAME).read_text())
    assert manifest["commit_sha"] == FAKE_SHA
    assert manifest["revision"] == "main"
    assert manifest["version"] == "v1.0"
    assert manifest["repo_id"] == download.REPO_ID
    assert result.commit_sha == FAKE_SHA


def test_resolve_token_reads_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HF_TOKEN", "hf_test")
    assert download.resolve_token() == "hf_test"


def test_resolve_token_returns_none_outside_kaggle(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("HF_TOKEN", raising=False)
    assert download.resolve_token() is None


def test_cli_download(tmp_path: Path, fake_hub: list[dict[str, Any]]) -> None:
    out = tmp_path / "raw"
    result = CliRunner().invoke(cli.app, ["data", "download", "--output-dir", str(out)])

    assert result.exit_code == 0, result.output
    assert FAKE_SHA in result.output
    assert fake_hub[0]["local_dir"] == out
    assert (out / download.MANIFEST_NAME).exists()


def test_cli_rejects_unknown_version(tmp_path: Path, fake_hub: list[dict[str, Any]]) -> None:
    result = CliRunner().invoke(
        cli.app, ["data", "download", "-o", str(tmp_path), "--version", "v2"]
    )

    assert result.exit_code != 0
    assert fake_hub == []
