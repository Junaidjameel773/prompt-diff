"""Command-line interface."""

from pathlib import Path
from typing import Annotated

import typer

from prompt_diff import __version__
from prompt_diff.cache import cache_dir, clear_cache
from prompt_diff.testset import TestSetError, load_testset

app = typer.Typer(help="A/B compare prompts or models on a YAML test set.", no_args_is_help=True)
cache_app = typer.Typer(help="Manage cached model outputs.", no_args_is_help=True)
app.add_typer(cache_app, name="cache")


@app.command()
def version() -> None:
    """Print the installed version."""
    typer.echo(__version__)


@app.command()
def validate(path: Annotated[Path, typer.Argument(help="Path to a YAML test set.")]) -> None:
    """Check that a test set file is well-formed."""
    try:
        cases = load_testset(path)
    except TestSetError as e:
        typer.echo(f"error: {e}", err=True)
        raise typer.Exit(1) from e
    typer.echo(f"ok: {len(cases)} cases in {path}")


@cache_app.command("clear")
def cache_clear() -> None:
    """Delete all cached outputs."""
    directory = cache_dir()
    typer.echo(f"removed {clear_cache(directory)} cached entries from {directory}")


if __name__ == "__main__":
    app()
