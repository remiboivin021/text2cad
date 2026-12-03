"""Command line interface: ``text2cad <group> <command>``."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer
from huggingface_hub.errors import GatedRepoError, HfHubHTTPError, RepositoryNotFoundError

from text2cad.data.download import (
    DEFAULT_REVISION,
    DEFAULT_VERSION,
    REPO_ID,
    DatasetVersion,
    download_dataset,
    resolve_token,
)

app = typer.Typer(help="Generate parametric 3D CAD models from natural language.")
data_app = typer.Typer(help="Dataset pipeline: download, convert, filter, export.")
app.add_typer(data_app, name="data")


@data_app.command("download")
def download(
    output_dir: Annotated[
        Path, typer.Option("--output-dir", "-o", help="Directory to write the dataset to.")
    ] = Path("data/raw"),
    version: Annotated[
        str, typer.Option("--version", help="Text2CAD dataset version: v1.0 or v1.1.")
    ] = DEFAULT_VERSION,
    revision: Annotated[
        str, typer.Option("--revision", help="Hugging Face commit hash, branch or tag.")
    ] = DEFAULT_REVISION,
) -> None:
    """Download the Text2CAD annotations, split file and DeepCAD sequences."""
    if version not in ("v1.0", "v1.1"):
        raise typer.BadParameter("must be v1.0 or v1.1", param_hint="--version")
    dataset_version: DatasetVersion = "v1.0" if version == "v1.0" else "v1.1"

    token = resolve_token()
    if token is None:
        typer.echo(
            "Warning: no HF_TOKEN found; the gated repository will refuse the download.",
            err=True,
        )

    try:
        result = download_dataset(
            output_dir, version=dataset_version, revision=revision, token=token
        )
    except GatedRepoError:
        typer.echo(
            f"Error: access to {REPO_ID} is gated. Accept its conditions on "
            f"https://huggingface.co/datasets/{REPO_ID} with the account that owns HF_TOKEN.",
            err=True,
        )
        raise typer.Exit(1) from None
    except RepositoryNotFoundError:
        typer.echo(f"Error: {REPO_ID} or revision {revision!r} not found.", err=True)
        raise typer.Exit(1) from None
    except HfHubHTTPError as error:
        typer.echo(f"Error: download failed: {error}", err=True)
        raise typer.Exit(1) from None

    typer.echo(f"Downloaded {REPO_ID} {result.version} at commit {result.commit_sha}")
    for name in result.files:
        typer.echo(f"  {output_dir / name}")
