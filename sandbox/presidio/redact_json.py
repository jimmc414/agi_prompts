#!/usr/bin/env python3
"""
JSON PII Redaction using Microsoft Presidio
Batch process JSON files to detect and redact personally identifiable information.
Handles nested structures, arrays, and JSON Lines format.
"""

import os
import sys
import json
import argparse
from pathlib import Path
from typing import List, Dict, Any, Union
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
    entities: List[str] = None
    score_threshold: float = 0.5
    method: str = 'replace'
    # JSON-specific: paths to process (e.g., ["user.name", "user.email"])
    include_paths: List[str] = None
    # Paths to skip
    exclude_paths: List[str] = None
    # Process string values only (skip numbers, booleans)
    strings_only: bool = True

    def __post_init__(self):
        if self.entities is None:
            self.entities = [
                "PERSON", "EMAIL_ADDRESS", "PHONE_NUMBER", "CREDIT_CARD",
                "US_SSN", "US_PASSPORT", "US_DRIVER_LICENSE", "IP_ADDRESS",
                "LOCATION", "DATE_TIME", "NRP", "MEDICAL_LICENSE", "URL"
            ]
        if self.exclude_paths is None:
            self.exclude_paths = []


class JSONPIIRedactor:
    """Handles PII detection and redaction for JSON data."""

    def __init__(self, config: RedactionConfig = None):
        self.config = config or RedactionConfig()
        self.analyzer = AnalyzerEngine()
        self.anonymizer = AnonymizerEngine()
        self.stats = {
            "objects_processed": 0,
            "fields_scanned": 0,
            "pii_found": 0,
            "entities_by_type": {}
        }

    def _get_path(self, current_path: List[str]) -> str:
        """Convert path list to dot notation string."""
        return ".".join(str(p) for p in current_path)

    def _should_process_path(self, path: str) -> bool:
        """Check if path should be processed based on config."""
        # Check exclusions first
        for exclude in self.config.exclude_paths:
            if path == exclude or path.startswith(exclude + "."):
                return False

        # If include paths specified, only process those
        if self.config.include_paths:
            for include in self.config.include_paths:
                if path == include or path.startswith(include + "."):
                    return True
            return False

        return True

    def redact_text(self, text: str) -> tuple:
        """Detect and redact PII from text, return (redacted_text, pii_count)."""
        if not text or not isinstance(text, str):
            return text, 0

        results = self.analyzer.analyze(
            text=text,
            entities=self.config.entities,
            language="en",
            score_threshold=self.config.score_threshold
        )

        if not results:
            return text, 0

        # Update stats
        for result in results:
            entity_type = result.entity_type
            self.stats["entities_by_type"][entity_type] = \
                self.stats["entities_by_type"].get(entity_type, 0) + 1

        # Configure operators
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

        return anonymized.text, len(results)

    def process_value(
        self,
        value: Any,
        current_path: List[str]
    ) -> tuple:
        """
        Process a value recursively.
        Returns (processed_value, changes_made).
        """
        path_str = self._get_path(current_path)
        changes = []

        # Handle None
        if value is None:
            return None, changes

        # Handle dictionaries (objects)
        if isinstance(value, dict):
            result = {}
            for key, val in value.items():
                new_path = current_path + [key]
                processed_val, sub_changes = self.process_value(val, new_path)
                result[key] = processed_val
                changes.extend(sub_changes)
            return result, changes

        # Handle lists (arrays)
        if isinstance(value, list):
            result = []
            for i, item in enumerate(value):
                new_path = current_path + [f"[{i}]"]
                processed_item, sub_changes = self.process_value(item, new_path)
                result.append(processed_item)
                changes.extend(sub_changes)
            return result, changes

        # Handle strings
        if isinstance(value, str):
            self.stats["fields_scanned"] += 1

            if not self._should_process_path(path_str):
                return value, changes

            redacted, pii_count = self.redact_text(value)
            self.stats["pii_found"] += pii_count

            if redacted != value:
                changes.append({
                    "path": path_str,
                    "original": value[:100] + ("..." if len(value) > 100 else ""),
                    "redacted": redacted[:100] + ("..." if len(redacted) > 100 else ""),
                    "pii_count": pii_count
                })

            return redacted, changes

        # Handle other types (numbers, booleans)
        if self.config.strings_only:
            return value, changes

        # Convert to string and process
        str_value = str(value)
        redacted, pii_count = self.redact_text(str_value)
        self.stats["pii_found"] += pii_count

        if redacted != str_value:
            changes.append({
                "path": path_str,
                "original": str_value,
                "redacted": redacted,
                "pii_count": pii_count
            })
            # Try to convert back to original type
            try:
                if isinstance(value, int):
                    return int(redacted), changes
                elif isinstance(value, float):
                    return float(redacted), changes
            except ValueError:
                pass
            return redacted, changes

        return value, changes

    def process_object(self, obj: Dict) -> tuple:
        """Process a single JSON object."""
        self.stats["objects_processed"] += 1
        processed, changes = self.process_value(obj, [])
        return processed, changes


def redact_json_file(
    input_path: str,
    output_path: str,
    config: RedactionConfig = None,
    preview_only: bool = False,
    preview_count: int = 3,
    jsonl: bool = False
) -> Dict:
    """
    Redact PII from a JSON file.

    Args:
        input_path: Path to input JSON file
        output_path: Path to output JSON file
        config: Redaction configuration
        preview_only: If True, only preview changes
        preview_count: Number of objects to preview
        jsonl: If True, treat as JSON Lines format

    Returns:
        Dictionary with processing statistics
    """
    redactor = JSONPIIRedactor(config)

    input_file = Path(input_path)
    if not input_file.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    print(f"\nProcessing: {input_path}")
    print(f"Output: {output_path}")
    print(f"Format: {'JSON Lines' if jsonl else 'JSON'}")
    print(f"Method: {redactor.config.method}")
    print("-" * 60)

    all_changes = []
    processed_data = []

    if jsonl:
        # JSON Lines format (one object per line)
        with open(input_path, 'r', encoding='utf-8') as f:
            for i, line in enumerate(f):
                if not line.strip():
                    continue

                obj = json.loads(line)
                processed, changes = redactor.process_object(obj)
                processed_data.append(processed)
                all_changes.extend(changes)

                if preview_only and len(all_changes) > 0 and i < preview_count:
                    print(f"\nObject {i + 1} changes:")
                    for change in changes:
                        print(f"  Path: {change['path']}")
                        print(f"    Before: {change['original']}")
                        print(f"    After:  {change['redacted']}")

                if (i + 1) % 1000 == 0:
                    print(f"  Processed {i + 1} objects...")

        # Write output
        if not preview_only:
            with open(output_path, 'w', encoding='utf-8') as f:
                for obj in processed_data:
                    f.write(json.dumps(obj) + '\n')

    else:
        # Standard JSON format
        with open(input_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # Handle both single object and array of objects
        if isinstance(data, list):
            for i, obj in enumerate(data):
                processed, changes = redactor.process_object(obj)
                processed_data.append(processed)
                all_changes.extend(changes)

                if preview_only and changes and i < preview_count:
                    print(f"\nObject {i + 1} changes:")
                    for change in changes[:5]:
                        print(f"  Path: {change['path']}")
                        print(f"    Before: {change['original']}")
                        print(f"    After:  {change['redacted']}")

                if (i + 1) % 1000 == 0:
                    print(f"  Processed {i + 1} objects...")

            if not preview_only:
                with open(output_path, 'w', encoding='utf-8') as f:
                    json.dump(processed_data, f, indent=2)
        else:
            processed, changes = redactor.process_object(data)
            all_changes.extend(changes)

            if preview_only and changes:
                print("\nChanges found:")
                for change in changes[:10]:
                    print(f"  Path: {change['path']}")
                    print(f"    Before: {change['original']}")
                    print(f"    After:  {change['redacted']}")

            if not preview_only:
                with open(output_path, 'w', encoding='utf-8') as f:
                    json.dump(processed, f, indent=2)

    # Print statistics
    print("\n" + "=" * 60)
    print("Redaction Summary")
    print("=" * 60)
    print(f"Objects processed: {redactor.stats['objects_processed']}")
    print(f"Fields scanned: {redactor.stats['fields_scanned']}")
    print(f"PII instances found: {redactor.stats['pii_found']}")
    print(f"Fields modified: {len(all_changes)}")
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
        description="Redact PII from JSON files using Microsoft Presidio",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic usage
  python redact_json.py input.json output.json

  # Process JSON Lines format
  python redact_json.py input.jsonl output.jsonl --jsonl

  # Preview changes
  python redact_json.py input.json output.json --preview

  # Only process specific paths
  python redact_json.py input.json output.json --include "user.name,user.email,contact"

  # Exclude certain paths
  python redact_json.py input.json output.json --exclude "metadata,_id"
        """
    )

    parser.add_argument("input", help="Input JSON file path")
    parser.add_argument("output", help="Output JSON file path")
    parser.add_argument(
        "--jsonl",
        action="store_true",
        help="Treat as JSON Lines format (one object per line)"
    )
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
        "--include",
        help="Comma-separated list of paths to process (e.g., 'user.name,email')"
    )
    parser.add_argument(
        "--exclude",
        help="Comma-separated list of paths to skip"
    )
    parser.add_argument(
        "--preview",
        action="store_true",
        help="Preview changes without writing output"
    )
    parser.add_argument(
        "--preview-count",
        type=int,
        default=3,
        help="Number of objects to show in preview (default: 3)"
    )

    args = parser.parse_args()

    # Build configuration
    config = RedactionConfig(
        method=args.method,
        score_threshold=args.threshold,
        include_paths=args.include.split(",") if args.include else None,
        exclude_paths=args.exclude.split(",") if args.exclude else []
    )

    try:
        stats = redact_json_file(
            input_path=args.input,
            output_path=args.output,
            config=config,
            preview_only=args.preview,
            preview_count=args.preview_count,
            jsonl=args.jsonl
        )
        return 0
    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
