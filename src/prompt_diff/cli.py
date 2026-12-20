"""Command-line interface."""

from pathlib import Path
from typing import Annotated

import typer

from prompt_diff import __version__
from prompt_diff.testset import TestSetError, load_testset

app = typer.Typer(help="A/B compare prompts or models on a YAML test set.", no_args_is_help=True)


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


if __name__ == "__main__":
    app()
