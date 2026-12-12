import logging
from pathlib import Path

import click

from src.utils.logger import configure_logging
from src.workflows.analyze_market import analyze_market
from src.workflows.build_profile import build_profile
from src.workflows.interview import run_interview
from src.workflows.target_posting import (
    target_posting,
    target_slug_from_filename,
)


_LOGGER = logging.getLogger("interview_coach.cli")


@click.group()
@click.option("--debug", is_flag=True, help="Enable safe debug logging.")
@click.option(
    "--log-file",
    type=click.Path(path_type=Path, dir_okay=False, writable=True),
    help="Write logs to this file instead of stderr.",
)
def cli(debug: bool, log_file: Path | None) -> None:
    """Interview Coach command-line tools."""
    configure_logging(debug=debug, log_file=log_file)


@cli.command("analyze-market")
@click.option(
    "--model",
    help="OpenRouter model override (defaults to OPENROUTER_MODEL).",
)
def analyze_market_command(model: str | None) -> None:
    """Extract job postings and generate a market-analysis report."""
    analysis = analyze_market(model=model)
    click.echo(f"Analyzed {analysis.total_postings} saved job postings.")
    click.echo("JSON: data/analysis/market-analysis.json")
    click.echo("Report: reports/market-analysis.md")


@cli.command("build-profile")
@click.option(
    "--model",
    help="OpenRouter model override (defaults to OPENROUTER_MODEL).",
)
def build_profile_command(model: str | None) -> None:
    """Extract the resume and generate an interview probe map."""
    probe_map = build_profile(model=model)
    click.echo(
        f"Built {len(probe_map.strengths)} strengths and "
        f"{len(probe_map.probes)} interview probes."
    )
    click.echo("Profile: data/profile/resume.json")
    click.echo("JSON: data/analysis/probe-map.json")
    click.echo("Report: reports/probe-map.md")


@cli.command("target")
@click.argument(
    "posting_pdf",
    type=click.Path(
        path_type=Path,
        exists=True,
        file_okay=True,
        dir_okay=False,
        readable=True,
    ),
)
@click.option(
    "--model",
    help="OpenRouter model override (defaults to OPENROUTER_MODEL).",
)
def target_command(posting_pdf: Path, model: str | None) -> None:
    """Extract and research one target job posting PDF."""
    posting, research = target_posting(posting_pdf, model=model)
    target_slug = target_slug_from_filename(posting_pdf.name)
    click.echo(f"Target: {posting.job_title or 'Unknown job title'}")
    click.echo(f"Research status: {research.status}")
    if research.message:
        click.echo(f"Research note: {research.message}")
    click.echo(f"Posting JSON: data/targets/{target_slug}.json")
    click.echo(f"Research JSON: data/targets/{target_slug}.research.json")


@cli.command("interview")
@click.option(
    "--target",
    "target_slug",
    required=True,
    help="Target slug from data/targets/<slug>.json.",
)
@click.option(
    "--model",
    help="OpenRouter model override (defaults to OPENROUTER_MODEL).",
)
@click.pass_context
def interview_command(
    context: click.Context,
    target_slug: str,
    model: str | None,
) -> None:
    """Run a staged, interactive interview for a target posting."""
    root_context = context.find_root()
    session_dir = run_interview(
        target_slug=target_slug,
        model=model,
        debug=bool(root_context.params.get("debug")),
        log_file=root_context.params.get("log_file"),
    )
    click.echo(f"Interview session: {session_dir}")
    click.echo(f"Transcript: {session_dir / 'transcript.jsonl'}")
    if bool(root_context.params.get("debug")):
        debug_log = root_context.params.get("log_file") or session_dir / "debug.log"
        click.echo(f"Debug log: {debug_log}")


if __name__ == "__main__":
    cli()
