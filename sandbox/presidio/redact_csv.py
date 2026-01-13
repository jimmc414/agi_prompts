#!/usr/bin/env python3
"""
CSV PII Redaction using Microsoft Presidio
Batch process CSV files to detect and redact personally identifiable information.
"""

import os
import sys
import csv
import argparse
from pathlib import Path
from typing import List, Dict, Optional
from dataclasses import dataclass

try:
    from presidio_analyzer import AnalyzerEngine, RecognizerResult
    from presidio_anonymizer import AnonymizerEngine
    from presidio_anonymizer.entities import OperatorConfig
except ImportError:
    print("ERROR: Presidio not installed. Run:")
    print("  pip install presidio-analyzer presidio-anonymizer")
    print("  python -m spacy download en_core_web_lg")
    sys.exit(1)


@dataclass
class RedactionConfig:
    """Configuration for PII redaction."""
    # Entity types to detect
    entities: List[str] = None
    # Minimum confidence score (0-1)
    score_threshold: float = 0.5
    # Redaction method: 'replace', 'hash', 'mask', 'encrypt'
    method: str = 'replace'
    # Columns to process (None = all columns)
    columns: List[str] = None
    # Columns to skip
    skip_columns: List[str] = None

    def __post_init__(self):
        if self.entities is None:
            self.entities = [
                "PERSON",
                "EMAIL_ADDRESS",
                "PHONE_NUMBER",
                "CREDIT_CARD",
                "US_SSN",
                "US_PASSPORT",
                "US_DRIVER_LICENSE",
                "IP_ADDRESS",
                "LOCATION",
                "DATE_TIME",
                "NRP",  # Nationality, Religion, Political group
                "MEDICAL_LICENSE",
                "URL"
            ]
        if self.skip_columns is None:
            self.skip_columns = []


class PIIRedactor:
    """Handles PII detection and redaction for text data."""

    def __init__(self, config: RedactionConfig = None):
        self.config = config or RedactionConfig()
        self.analyzer = AnalyzerEngine()
        self.anonymizer = AnonymizerEngine()
        self.stats = {
            "rows_processed": 0,
            "pii_found": 0,
            "entities_by_type": {}
        }

    def analyze_text(self, text: str) -> List[RecognizerResult]:
        """Detect PII in text."""
        if not text or not isinstance(text, str):
            return []

        results = self.analyzer.analyze(
            text=text,
            entities=self.config.entities,
            language="en",
            score_threshold=self.config.score_threshold
        )
        return results

    def redact_text(self, text: str, results: List[RecognizerResult] = None) -> str:
        """Redact PII from text based on analysis results."""
        if not text or not isinstance(text, str):
            return text

        if results is None:
            results = self.analyze_text(text)

        if not results:
            return text

        # Configure operators based on method
        operators = {}
        if self.config.method == 'replace':
            for entity_type in self.config.entities:
                operators[entity_type] = OperatorConfig(
                    "replace",
                    {"new_value": f"<{entity_type}>"}
                )
        elif self.config.method == 'hash':
            for entity_type in self.config.entities:
                operators[entity_type] = OperatorConfig("hash")
        elif self.config.method == 'mask':
            for entity_type in self.config.entities:
                operators[entity_type] = OperatorConfig(
                    "mask",
                    {"chars_to_mask": 100, "masking_char": "*", "from_end": False}
                )

        anonymized = self.anonymizer.anonymize(
            text=text,
            analyzer_results=results,
            operators=operators
        )

        return anonymized.text

    def process_value(self, value: str, column: str) -> tuple:
        """Process a single value and return (redacted_value, pii_count)."""
        if column in self.config.skip_columns:
            return value, 0

        if self.config.columns and column not in self.config.columns:
            return value, 0

        results = self.analyze_text(str(value) if value else "")

        # Update stats
        for result in results:
            entity_type = result.entity_type
            self.stats["entities_by_type"][entity_type] = \
                self.stats["entities_by_type"].get(entity_type, 0) + 1

        redacted = self.redact_text(str(value) if value else "", results)
        return redacted, len(results)

    def process_row(self, row: Dict[str, str]) -> Dict[str, str]:
        """Process a single row and redact PII."""
        redacted_row = {}
        row_pii_count = 0

        for column, value in row.items():
            redacted_value, pii_count = self.process_value(value, column)
            redacted_row[column] = redacted_value
            row_pii_count += pii_count

        self.stats["rows_processed"] += 1
        self.stats["pii_found"] += row_pii_count

        return redacted_row


def redact_csv_file(
    input_path: str,
    output_path: str,
    config: RedactionConfig = None,
    preview_only: bool = False,
    preview_rows: int = 5
) -> Dict:
    """
    Redact PII from a CSV file.

    Args:
        input_path: Path to input CSV file
        output_path: Path to output CSV file
        config: Redaction configuration
        preview_only: If True, only preview changes without writing
        preview_rows: Number of rows to preview

    Returns:
        Dictionary with processing statistics
    """
    redactor = PIIRedactor(config)

    input_file = Path(input_path)
    if not input_file.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    print(f"\nProcessing: {input_path}")
    print(f"Output: {output_path}")
    print(f"Method: {redactor.config.method}")
    print(f"Score threshold: {redactor.config.score_threshold}")
    print("-" * 60)

    rows_to_write = []

    with open(input_path, 'r', newline='', encoding='utf-8') as infile:
        reader = csv.DictReader(infile)
        fieldnames = reader.fieldnames

        for i, row in enumerate(reader):
            redacted_row = redactor.process_row(row)
            rows_to_write.append(redacted_row)

            # Show preview
            if preview_only and i < preview_rows:
                print(f"\nRow {i + 1}:")
                for col in fieldnames:
                    orig = row.get(col, "")
                    redc = redacted_row.get(col, "")
                    if orig != redc:
                        print(f"  {col}:")
                        print(f"    Before: {orig[:80]}{'...' if len(str(orig)) > 80 else ''}")
                        print(f"    After:  {redc[:80]}{'...' if len(str(redc)) > 80 else ''}")

            # Progress indicator
            if (i + 1) % 1000 == 0:
                print(f"  Processed {i + 1} rows...")

    # Write output file if not preview only
    if not preview_only:
        with open(output_path, 'w', newline='', encoding='utf-8') as outfile:
            writer = csv.DictWriter(outfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows_to_write)

    # Print statistics
    print("\n" + "=" * 60)
    print("Redaction Summary")
    print("=" * 60)
    print(f"Rows processed: {redactor.stats['rows_processed']}")
    print(f"PII instances found: {redactor.stats['pii_found']}")
    print("\nPII by type:")
    for entity_type, count in sorted(
        redactor.stats["entities_by_type"].items(),
        key=lambda x: x[1],
        reverse=True
    ):
        print(f"  {entity_type}: {count}")

    if preview_only:
        print("\n[PREVIEW MODE - No files were modified]")

    return redactor.stats


def main():
    parser = argparse.ArgumentParser(
        description="Redact PII from CSV files using Microsoft Presidio",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic usage
  python redact_csv.py input.csv output.csv

  # Preview changes without modifying files
  python redact_csv.py input.csv output.csv --preview

  # Use masking instead of replacement
  python redact_csv.py input.csv output.csv --method mask

  # Only process specific columns
  python redact_csv.py input.csv output.csv --columns name,email,phone

  # Skip certain columns
  python redact_csv.py input.csv output.csv --skip-columns id,created_date
        """
    )

    parser.add_argument("input", help="Input CSV file path")
    parser.add_argument("output", help="Output CSV file path")
    parser.add_argument(
        "--method",
        choices=["replace", "hash", "mask"],
        default="replace",
        help="Redaction method (default: replace)"
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.5,
        help="Minimum confidence score 0-1 (default: 0.5)"
    )
    parser.add_argument(
        "--columns",
        help="Comma-separated list of columns to process"
    )
    parser.add_argument(
        "--skip-columns",
        help="Comma-separated list of columns to skip"
    )
    parser.add_argument(
        "--preview",
        action="store_true",
        help="Preview changes without writing output"
    )
    parser.add_argument(
        "--preview-rows",
        type=int,
        default=5,
        help="Number of rows to show in preview (default: 5)"
    )

    args = parser.parse_args()

    # Build configuration
    config = RedactionConfig(
        method=args.method,
        score_threshold=args.threshold,
        columns=args.columns.split(",") if args.columns else None,
        skip_columns=args.skip_columns.split(",") if args.skip_columns else []
    )

    try:
        stats = redact_csv_file(
            input_path=args.input,
            output_path=args.output,
            config=config,
            preview_only=args.preview,
            preview_rows=args.preview_rows
        )
        return 0
    except Exception as e:
        print(f"\nERROR: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
