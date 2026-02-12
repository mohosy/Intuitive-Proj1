#!/usr/bin/env python3
import argparse
import json
import os

from src.ingestion.pipeline import run_pipeline


def main() -> None:
    parser = argparse.ArgumentParser(description="Run ingestion pipeline.")
    parser.add_argument("--no-generate", action="store_true", help="Reuse existing input files.")
    args = parser.parse_args()

    database_url = os.getenv("DATABASE_URL", "postgresql://pipeline:pipeline@localhost:5432/pipeline")
    result = run_pipeline(database_url=database_url, generate_input=not args.no_generate)
    print(json.dumps(result.__dict__, sort_keys=True))


if __name__ == "__main__":
    main()
