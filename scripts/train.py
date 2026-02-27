#!/usr/bin/env python3
"""
Train the chatbot from custom data files.
Supports JSON and CSV import.

Usage:
    python scripts/train.py                          # load all from training_data/
    python scripts/train.py --file my_faqs.json      # load specific file
    python scripts/train.py --csv my_faqs.csv        # import CSV (question,answer columns)
"""

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TRAINING_DIR = ROOT / "training_data"


def import_csv(csv_path: str, output_path: Optional[str] = None):
    """Convert a CSV file (question,answer) into chatbot JSON training format."""
    faqs = []
    with open(csv_path, "r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            q = row.get("question", row.get("Question", "")).strip()
            a = row.get("answer", row.get("Answer", "")).strip()
            if q and a:
                faqs.append({"question": q, "answer": a})

    out = {"faq": faqs}
    out_path = output_path or str(TRAINING_DIR / (Path(csv_path).stem + ".json"))
    with open(out_path, "w") as f:
        json.dump(out, f, indent=2)
    print(f"✅ Imported {len(faqs)} FAQs from CSV → {out_path}")
    return out_path


def validate_training_file(path: str):
    """Validate a JSON training file."""
    with open(path, "r") as f:
        data = json.load(f)

    issues = []
    intent_count = 0
    faq_count = 0

    if "intents" in data:
        for i, intent in enumerate(data["intents"]):
            intent_count += 1
            if not intent.get("tag"):
                issues.append(f"Intent #{i}: missing 'tag'")
            if not intent.get("patterns"):
                issues.append(f"Intent #{i} ({intent.get('tag', '?')}): no patterns")
            if not intent.get("responses"):
                issues.append(f"Intent #{i} ({intent.get('tag', '?')}): no responses")

    if "faq" in data:
        for i, faq in enumerate(data["faq"]):
            faq_count += 1
            if not faq.get("question"):
                issues.append(f"FAQ #{i}: missing question")
            if not faq.get("answer"):
                issues.append(f"FAQ #{i}: missing answer")

    print(f"📄 {Path(path).name}: {intent_count} intents, {faq_count} FAQs")
    if issues:
        for issue in issues:
            print(f"  ⚠️  {issue}")
    else:
        print("  ✅ All valid!")
    return len(issues) == 0


def main():
    parser = argparse.ArgumentParser(description="SMB Chatbot Training Tool")
    parser.add_argument("--file", help="Specific JSON training file to validate")
    parser.add_argument("--csv", help="Import FAQ data from CSV (question,answer columns)")
    parser.add_argument("--output", help="Output path for CSV import")
    args = parser.parse_args()

    if args.csv:
        import_csv(args.csv, args.output)
        return

    if args.file:
        files = [args.file]
    else:
        files = sorted(TRAINING_DIR.glob("*.json"))

    if not files:
        print("No training files found. Add JSON files to training_data/")
        sys.exit(1)

    print(f"🔍 Validating {len(files)} training file(s)...\n")
    all_valid = True
    for f in files:
        if not validate_training_file(str(f)):
            all_valid = False

    print()
    if all_valid:
        print("✅ All training data is valid! Start the server to use it.")
    else:
        print("⚠️  Some issues found. Fix them before running the chatbot.")


if __name__ == "__main__":
    main()
