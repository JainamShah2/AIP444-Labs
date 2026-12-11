# AGENTS.md

## Project

A byte-preserving media Data URI library and CLI.
Supports canonical Base64 and a 1 MiB decoded-size limit.
Read CONTRACT.md before writing tests or implementation.

## Tech Stack

- Python type hints + Pydantic v2 + pytest
- Pi with an OpenRouter model

## Structure

- src/ — Library source and CLI
- tests/ — Tests
- tests/fixtures/ — Committed, read-only test inputs

## Commands

- npm test / python -m pytest — Run tests

## Conventions

- Write and review tests before implementing each phase
- Stop after the Red phase so I can verify and commit it
- Do not weaken tests to make an implementation pass
- Propose any contract or test correction before changing it
- Use DataURIError for invalid media data; preserve I/O errors
- Preserve bytes exactly, including SVG and non-UTF-8 data
- Never overwrite an existing decode destination
- Use temporary directories for test-generated files
- Prefer standard-library APIs; discuss new dependencies first
- Add JSDoc/docstrings to public functions
- Report checks actually run and anything unverified
- Do not commit, merge, push, or change files outside this lab