from pathlib import Path


DIRECTORIES = (
    "input/postings",
    "input/targets",
    "src",
    "data/postings",
    "data/profile",
    "data/analysis",
    "data/targets",
    "data/interviews",
    "reports/interviews",
    "eval",
    "docs",
)


def main() -> None:
    project_root = Path(__file__).resolve().parent
    for directory in DIRECTORIES:
        (project_root / directory).mkdir(parents=True, exist_ok=True)


if __name__ == "__main__":
    main()
