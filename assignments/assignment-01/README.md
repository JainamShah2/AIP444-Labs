# AIP444 Assignment 1: AI Code Review

This CLI reviews staged Git changes or one source file with two parallel
assistants, The Maintainability Critic and The Senior Architect then asks a
separate Lead Developer model to verify and synthesize their findings into a
self-contained HTML report.

## Requirements

- Python 3.10 or newer
- An OpenRouter API key
- `git` for Git Mode
- `ripgrep` (`rg`) on `PATH`, or Visual Studio Code installed for its bundled
  Windows ripgrep executable

Install the dependency from this directory:

```powershell
python -m pip install -r requirements.txt
```

The default reviewer model is `openai/gpt-4o-mini`; the default judge model is
`openai/gpt-4.1-mini`. Both are configurable with `OPENROUTER_REVIEW_MODEL`
and `OPENROUTER_JUDGE_MODEL`. They must be different. Confirm that your chosen
OpenRouter models currently support tool calling and, for the reviewers,
structured JSON output before changing the defaults.

## Usage

Run these commands from this directory:

```powershell
# Review a specific file and show tool calls and intermediate findings
python review.py --debug --file bad_code.py

# Review staged changes
git add .\bad_code.py
python review.py

# Choose the HTML report path
python review.py --file bad_code.py --output .\my-review.html
```

Without `--file`, the CLI reviews `git diff --staged`. If there are no staged
changes, it exits with a useful message. `--debug` writes reviewer state,
tool calls and bounded outputs, and each reviewer's structured findings to
stderr; normal stdout reports the saved HTML path.

`read_file` and `ripgrep` restrict access to repository files and cap returned
context. The final report must contain embedded CSS and is rejected if it
contains scripts, event handlers, or external resources.

## Architecture

- `review.py`: CLI, staged/file input, configuration, orchestration, and report
  output.
- `reviewer.py`: parallel reviewer requests, bounded function-call loops,
  structured-response validation, and synthesis.
- `tools.py`: repository-scoped, line-numbered file reading and ripgrep.
- `prompts.py`: the two reviewer personas and judge instructions.
- `schemas.py`: OpenAI-compatible function definitions and JSON Schema.
- `bad_code.py`: intentionally flawed golden-dataset input.

## Evaluation and reflection notes

Capture both the File Mode run above and a Git Mode run with `git status`
showing staged files. Keep the generated HTML report and terminal captures for
submission.

For the final reflection, record the OpenRouter models tested, response
quality, latency, and the cost shown in OpenRouter for each full review. No
live model calls or cost estimates are fabricated by this project README.
Also describe prompt/tool issues encountered and how AI assistance was used.

| Role | Model | Tested? | Approx. review cost / observations |
| --- | --- | --- | --- |
| Parallel reviewers | `openai/gpt-4o-mini` | Not yet | Record after a live run |
| Lead Developer | `openai/gpt-4.1-mini` | Not yet | Record after a live run |

AI assistance was used to plan and scaffold this project. Review the code and
be prepared to explain its behavior before submission; add your own notes about
what you changed and how helpful the assistance was.
