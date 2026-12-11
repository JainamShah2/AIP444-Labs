Accept only data:<supported-mime-type>;base64,<payload>, with the exact lowercase spelling shown above. Reject additional parameters, omitted MIME types, and non-Base64 Data URIs.
Require canonical standard Base64. Reject whitespace, URL-safe - and _, misplaced or excess padding, missing required padding, and noncanonical padding bits. Decoding and re-encoding the payload must produce exactly the original payload. Validate the alphabet and structure too: some decoders silently discard invalid characters.
Reject empty content. A valid decoded payload contains at least one byte.
Set the maximum decoded media size to 1,048,576 bytes (1 MiB), inclusive. This applies to file encoding, buffer/bytes encoding, parsing, and decoding. It is a limit on media bytes, not URI characters.
Include the decoded byte count in every returned DataURI object as byteLength (TS) or byte_length (Python).
Determine an input file's MIME type from its final extension, case-insensitively. .jpg and .jpeg both map to image/jpeg. A filename without a supported extension is an error.
Preserve bytes exactly. This library does not identify media formats from their contents, check that an image is viewable, or sanitize SVG. A JPEG named photo.png will be labeled image/png; document this limitation rather than pretending to detect it.
Decoding to a file must never overwrite an existing file. Use exclusive file creation, not a separate “does it exist?” check followed by a normal write. Validate the URI before creating the destination.
Use the supplied DataURIError for invalid URI syntax, unsupported media types/extensions, invalid Base64, empty content, and size-limit failures. Preserve ordinary filesystem errors for missing files, existing destinations, permission failures, and other I/O problems. Exact error wording is not part of the contract, but messages should explain the problem.

## CLI

Commands:
- `python -m src.cli encode <media-file>`
- `python -m src.cli inspect <data-uri-file>`

Requirements:
- Use the library's public API (`src`) rather than duplicating encoding or parsing logic.
- `encode`: Read a media file and print only the complete Data URI followed by one final newline to stdout.
- `inspect`: Read a strict UTF-8 text file containing a Data URI (reject invalid UTF-8) and print only a single JSON object followed by one final newline to stdout with exact keys: `mediaType`, `category`, `byteLength`, and `sha256` (64 lowercase hex characters computed from the decoded media bytes, not the URI or Base64 text).
- For `inspect`, remove only an optional trailing `\n` or `\r\n` from the file contents; do not use general whitespace stripping (`strip()`).
- Apply the 1 MiB size limit to the decoded media bytes, not the URI text file size.
- Keep stderr empty and exit with code `0` on success.
- On failure (invalid arguments, invalid input, or I/O error), print a helpful error message to stderr without stack traces, keep stdout empty, and exit with code `1`.
- Print usage to stdout and exit `0` for standalone `--help`.
- Print usage to stderr and exit `1` for no arguments, unknown commands, missing arguments, or extra arguments.
- Support filenames containing spaces without invoking a shell.