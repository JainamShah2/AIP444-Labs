from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime
from pathlib import Path
from threading import Lock

from dotenv import load_dotenv
from openai import OpenAI

from reviewer import ReviewEngine
from tools import WorkspaceTools

MAX_INPUT_CHARS = 30_000


def find_repository_root(start: Path) -> Path:
    current = start.resolve()
    for candidate in (current, *current.parents):
        if (candidate / ".git").exists():
            return candidate
    return current


def load_review_input(file_path: str | None, root: Path) -> tuple[str, str] | None:
    if file_path is not None:
        path = Path(file_path)
        if not path.is_absolute():
            path = Path.cwd() / path
        path = path.resolve()
        try:
            path.relative_to(root.resolve())
        except ValueError as exc:
            raise RuntimeError("The review file must be inside the repository.") from exc
        if not path.is_file():
            raise RuntimeError(f"File not found: {path}")
        try:
            content = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            raise RuntimeError(f"Could not read {path}: {exc}") from exc
        return path.relative_to(root.resolve()).as_posix(), content

    import subprocess

    try:
        result = subprocess.run(
            ["git", "diff", "--staged", "--no-ext-diff", "--unified=3"],
            cwd=root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    except OSError as exc:
        raise RuntimeError(f"Could not run git: {exc}") from exc
    if result.returncode:
        detail = result.stderr.strip() or "git diff failed"
        raise RuntimeError(detail)
    if not result.stdout.strip():
        return None
    return "staged changes", result.stdout


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Review a file or staged Git changes with AI reviewers."
    )
    parser.add_argument("--file", help="Review a specific file instead of staged changes.")
    parser.add_argument("--debug", action="store_true", help="Log review activity to stderr.")
    parser.add_argument("--output", help="Write the HTML report to this path.")
    return parser.parse_args(argv)


def load_api_key(env_file: Path | None = None) -> str | None:
    dotenv_path = env_file or Path(__file__).resolve().parent / ".env"
    load_dotenv(dotenv_path=dotenv_path, override=True)
    return os.environ.get("OPENROUTER_API_KEY")


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    root = find_repository_root(Path.cwd())
    try:
        review_input = load_review_input(args.file, root)
        if review_input is None:
            print("No staged changes to review.")
            return 0

        source_name, source_text = review_input
        if len(source_text) > MAX_INPUT_CHARS:
            source_text = (
                source_text[:MAX_INPUT_CHARS]
                + "\n\n[Input truncated to control review size.]"
            )

        api_key = load_api_key()
        if not api_key:
            raise RuntimeError(
                "OPENROUTER_API_KEY was not found in the assignment .env file or environment."
            )

        review_model = os.environ.get(
            "OPENROUTER_REVIEW_MODEL", "openai/gpt-4o-mini"
        )
        judge_model = os.environ.get(
            "OPENROUTER_JUDGE_MODEL", "openai/gpt-4.1-mini"
        )
        if review_model == judge_model:
            raise RuntimeError(
                "The reviewer and judge must use different models. Set distinct "
                "OPENROUTER_REVIEW_MODEL and OPENROUTER_JUDGE_MODEL values."
            )

        log_lock = Lock()

        def debug_log(message: str) -> None:
            if args.debug:
                with log_lock:
                    print(message, file=sys.stderr, flush=True)

        client = OpenAI(
            api_key=api_key,
            base_url="https://openrouter.ai/api/v1",
            default_headers={
                "HTTP-Referer": "https://github.com/JainamShah2/AIP444-Labs",
                "X-Title": "AIP444 Assignment 1 Code Review",
            },
        )
        engine = ReviewEngine(
            client=client,
            tools=WorkspaceTools(root),
            review_model=review_model,
            judge_model=judge_model,
            debug_log=debug_log,
        )
        debug_log(f"[Input] Reviewing {source_name} ({len(source_text)} characters)")
        reports = engine.review_in_parallel(source_name, source_text)
        html_report = engine.synthesize(source_name, source_text, reports)

        output_arg = args.output or datetime.now().strftime(
            "review-%d-%m-%Y-%H-%M-%S.html"
        )
        output_path = Path(output_arg)
        if not output_path.is_absolute():
            output_path = Path.cwd() / output_path
        output_path.write_text(html_report, encoding="utf-8")
        print(f"HTML report saved to {output_path}")
        return 0
    except (OSError, RuntimeError) as exc:
        print(f"review: error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
