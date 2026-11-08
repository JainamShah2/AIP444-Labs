from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

MAX_FILE_LINES = 500
MAX_FILE_CHARS = 15_000
MAX_SEARCH_LINES = 100
MAX_SEARCH_CHARS = 12_000


class WorkspaceTools:
    def __init__(self, root: Path) -> None:
        self.root = root.resolve()

    def execute(self, name: str, arguments: dict[str, Any]) -> str:
        if not isinstance(arguments, dict):
            raise ValueError("Tool arguments must be a JSON object.")
        if name == "read_file":
            return self.read_file(
                file_path=arguments.get("file_path"),
                start_line=arguments.get("start_line"),
                end_line=arguments.get("end_line"),
            )
        if name == "ripgrep":
            return self.ripgrep(arguments.get("search_pattern"))
        raise ValueError(f"Unknown tool: {name}")

    def read_file(
        self,
        file_path: Any,
        start_line: Any = None,
        end_line: Any = None,
    ) -> str:
        if not isinstance(file_path, str) or not file_path.strip():
            raise ValueError("file_path must be a non-empty string.")
        path = Path(file_path)
        if not path.is_absolute():
            path = self.root / path
        path = path.resolve()
        try:
            path.relative_to(self.root)
        except ValueError as exc:
            raise ValueError("read_file only allows files inside the repository.") from exc
        if not path.is_file():
            return f"Error: file not found: {path.relative_to(self.root)}"
        if start_line is not None and (
            not isinstance(start_line, int) or isinstance(start_line, bool) or start_line < 1
        ):
            raise ValueError("start_line must be a positive integer or null.")
        if end_line is not None and (
            not isinstance(end_line, int) or isinstance(end_line, bool) or end_line < 1
        ):
            raise ValueError("end_line must be a positive integer or null.")
        first_line = start_line or 1
        if end_line is not None and end_line < first_line:
            raise ValueError("end_line must be greater than or equal to start_line.")

        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeError) as exc:
            return f"Error: could not read {path.relative_to(self.root)}: {exc}"
        requested_end = min(end_line or len(lines), len(lines))
        bounded_end = min(requested_end, first_line + MAX_FILE_LINES - 1)
        selected = lines[first_line - 1 : bounded_end]
        numbered = "\n".join(
            f"{first_line + index}: {line}" for index, line in enumerate(selected)
        )
        if not numbered:
            numbered = "[No lines in requested range.]"
        truncated = bounded_end < requested_end
        if len(numbered) > MAX_FILE_CHARS:
            numbered = numbered[:MAX_FILE_CHARS] + "\n[File output truncated.]"
            truncated = True
        if truncated:
            numbered += "\n[File output truncated; request a focused line range for more context.]"
        return f"File: {path.relative_to(self.root).as_posix()}\n{numbered}"

    def ripgrep(self, search_pattern: Any) -> str:
        if not isinstance(search_pattern, str) or not search_pattern:
            raise ValueError("search_pattern must be a non-empty string.")
        command = [
            self._ripgrep_executable(),
            "--line-number",
            "--no-heading",
            "--color",
            "never",
            "--max-count",
            "30",
            "--max-filesize",
            "1M",
            "--max-columns",
            "500",
            "--max-columns-preview",
            "--glob",
            "!.git/**",
            "--glob",
            "!.venv/**",
            "--glob",
            "!node_modules/**",
            "--glob",
            "!__pycache__/**",
            "--",
            search_pattern,
            ".",
        ]
        try:
            result = subprocess.run(
                command,
                cwd=self.root,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=15,
                check=False,
            )
        except FileNotFoundError as exc:
            raise RuntimeError(
                "ripgrep executable could not be started; install it or add it to PATH."
            ) from exc
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError("ripgrep search timed out after 15 seconds.") from exc
        except OSError as exc:
            raise RuntimeError(f"Could not run ripgrep: {exc}") from exc

        if result.returncode == 1:
            return "No matches found."
        if result.returncode > 1:
            detail = result.stderr.strip() or f"ripgrep exited with status {result.returncode}"
            raise RuntimeError(detail)
        output_lines = result.stdout.splitlines()
        output = "\n".join(output_lines[:MAX_SEARCH_LINES])
        truncated = len(output_lines) > MAX_SEARCH_LINES or len(output) > MAX_SEARCH_CHARS
        if len(output) > MAX_SEARCH_CHARS:
            output = output[:MAX_SEARCH_CHARS]
        if truncated:
            output += "\n[Search output truncated.]"
        return output or "No matches found."

    @staticmethod
    def _ripgrep_executable() -> str:
        executable = shutil.which("rg")
        if executable:
            return executable

        local_app_data = os.environ.get("LOCALAPPDATA")
        if local_app_data:
            vscode_root = Path(local_app_data) / "Programs" / "Microsoft VS Code"
            bundled_executables = list(
                vscode_root.glob(
                    "*/resources/app/node_modules.asar.unpacked/"
                    "@vscode/ripgrep-universal/bin/win32-x64/rg.exe"
                )
            )
            bundled_executables.append(
                vscode_root
                / "resources/app/node_modules.asar.unpacked/"
                "@vscode/ripgrep-universal/bin/win32-x64/rg.exe"
            )
            for candidate in reversed(bundled_executables):
                if candidate.is_file():
                    return str(candidate)

        return "rg"
