"""Download the Text2CAD dataset from the Hugging Face Hub.

The Hugging Face repository holds several hundred GB of rendered images. Only the
files needed to build (prompt, CAD code) pairs are downloaded:

- the annotation CSV of the selected dataset version,
- the train / val / test split file of that version,
- ``cad_seq.zip``, the DeepCAD JSON construction sequences.

The repository is gated: accept its conditions on the dataset page with the
account that owns the token before downloading.
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal

from huggingface_hub import HfApi, snapshot_download

REPO_ID = "SadilKhan/Text2CAD"

# Commit of SadilKhan/Text2CAD pinned for reproducible runs (2025-06-11).
DEFAULT_REVISION = "422d4c93198c3cd98d5c2092c0ab214b3a76a68d"

DatasetVersion = Literal["v1.0", "v1.1"]
DEFAULT_VERSION: DatasetVersion = "v1.1"

MANIFEST_NAME = "download_manifest.json"


@dataclass(frozen=True)
class DownloadResult:
    """What was downloaded, written next to the data as ``download_manifest.json``."""

    repo_id: str
    revision: str
    commit_sha: str
    version: DatasetVersion
    files: list[str]
    output_dir: str


def files_for_version(version: DatasetVersion) -> list[str]:
    """Return the repository paths needed for one dataset version."""
    return [
        f"text2cad_{version}/text2cad_{version}.csv",
        f"text2cad_{version}/train_test_val.json",
        "cad_seq.zip",
    ]


def resolve_token() -> str | None:
    """Read the Hugging Face token from ``HF_TOKEN``, then from Kaggle secrets.

    Returns ``None`` when no token is found; the download then fails on the gated
    repository with an explicit error.
    """
    token = os.environ.get("HF_TOKEN")
    if token:
        return token
    try:
        from kaggle_secrets import UserSecretsClient  # type: ignore[import-not-found]
    except ImportError:
        return None
    try:
        secret: str = UserSecretsClient().get_secret("HF_TOKEN")
    except Exception:  # Kaggle raises a generic error when the secret is not attached.
        return None
    return secret or None


def download_dataset(
    output_dir: Path,
    *,
    version: DatasetVersion = DEFAULT_VERSION,
    revision: str = DEFAULT_REVISION,
    token: str | None = None,
) -> DownloadResult:
    """Download the files of one dataset version into ``output_dir``.

    Files already present at the same revision are not downloaded again. The
    resolved commit hash is written to ``output_dir / download_manifest.json``.
    """
    commit_sha = HfApi(token=token).dataset_info(REPO_ID, revision=revision).sha
    if commit_sha is None:
        raise RuntimeError(f"Cannot resolve revision {revision!r} of {REPO_ID}")

    files = files_for_version(version)
    output_dir.mkdir(parents=True, exist_ok=True)
    snapshot_download(
        repo_id=REPO_ID,
        repo_type="dataset",
        revision=commit_sha,
        allow_patterns=files,
        local_dir=output_dir,
        token=token,
    )

    result = DownloadResult(
        repo_id=REPO_ID,
        revision=revision,
        commit_sha=commit_sha,
        version=version,
        files=files,
        output_dir=str(output_dir),
    )
    (output_dir / MANIFEST_NAME).write_text(json.dumps(asdict(result), indent=2) + "\n")
    return result
