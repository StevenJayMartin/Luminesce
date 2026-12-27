#!/usr/bin/env python3
"""
Luminesce Genesis
Validate and preview initial project knowledge.
"""

import argparse
import json
from pathlib import Path
import urllib.request
import urllib.error


def preview_genesis(file_path):
    """Validate and display a Genesis knowledge package."""

    path = Path(file_path)

    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    required = [
        "project",
        "assistant_name",
        "business_name",
        "industry",
        "purpose",
        "knowledge",
    ]

    for field in required:
        if field not in data:
            raise ValueError(f"Missing required field: {field}")

    if not isinstance(data["knowledge"], list):
        raise ValueError("Knowledge must be a list")

    print("\nLUMINESCE GENESIS")
    print("=" * 50)

    print(f"Project:   {data['project']}")
    print(f"Assistant: {data['assistant_name']}")
    print(f"Business:  {data['business_name']}")
    print(f"Industry:  {data['industry']}")
    print(f"Purpose:   {data['purpose']}")

    print(f"\nKnowledge records: {len(data['knowledge'])}")

    for number, record in enumerate(data["knowledge"], start=1):
        for field in ("content", "source_type", "source"):
            if field not in record:
                raise ValueError(
                    f"Record {number} missing required field: {field}"
                )

        print(f"\n[{number}] {record['content']}")
        print(
            f"    Source: {record['source_type']} / "
            f"{record['source']}"
        )

    print("\nValidation: PASS")
    print("Preview only. No knowledge was imported.")


def import_genesis(file_path):
    """Import Genesis knowledge through the local RAG API."""

    path = Path(file_path)

    # Preview and validate before importing.
    preview_genesis(path)

    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    project = data["project"]
    records = data["knowledge"]

    print(f"\nReady to import {len(records)} records into '{project}'.")

    confirmation = input(
        f"Type '{project}' to confirm import: "
    )

    if confirmation != project:
        print("Import cancelled.")
        return

    endpoint = "http://127.0.0.1:8001/knowledge"

    for number, record in enumerate(records, start=1):
        payload = {
            "project": project,
            "content": record["content"],
            "source_type": record["source_type"],
            "source": record["source"],
        }

        request = urllib.request.Request(
            endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                result = json.load(response)

            print(
                f"[{number}/{len(records)}] "
                f"Stored: {result['id']}"
            )

        except urllib.error.URLError as error:
            print(f"Import failed at record {number}: {error}")
            return

    print("\nGENESIS IMPORT COMPLETE")
    

def main():
    parser = argparse.ArgumentParser(
        description="Luminesce Genesis Onboarding"
    )

    parser.add_argument(
        "file",
        help="Path to Genesis JSON file"
    )

    parser.add_argument(
        "--import",
        dest="do_import",
        action="store_true",
        help="Import Genesis knowledge into RAG"
    )

    args = parser.parse_args()

    if args.do_import:
        import_genesis(args.file)
    else:
        preview_genesis(args.file)
        

if __name__ == "__main__":
    main()