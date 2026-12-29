"""Run the held-out questions and write their score separately from the development benchmark.

The questions in questions_heldout.json were written after the retrieval threshold, prompts and
chunking were fixed. Do not tune anything against them; if you do, they stop being held out.

    python eval/run_heldout.py                  # ask every question
    python eval/run_heldout.py --retry-errors   # ask again only those that ended in an API error
"""

import argparse
import hashlib
import json
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from eval.run_eval import ask_item
from eval.scoring import score_item, summarize_results
from src.config import GEMINI_EMBED_MODEL, GEMINI_MODEL, SCORE_THRESHOLD
from src.shared_index import ensure_shared_index
from src.vectorstore import VectorStore

QUESTIONS = PROJECT_ROOT / "eval" / "questions_heldout.json"
RESULTS = PROJECT_ROOT / "eval" / "results" / "heldout.json"
REPORT = PROJECT_ROOT / "eval" / "HELDOUT.md"


def questions_digest() -> str:
    """Hash of the question set, independent of line endings."""
    return hashlib.sha256(QUESTIONS.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:16]


def render_report(run: Dict[str, Any]) -> str:
    summary = run["summary"]
    lines = [
        "# Held-out Evaluation",
        "",
        f"{summary['passed']} of {summary['total_questions']} passed ({summary['overall_pass_rate']}%), "
        f"{summary['failed']} failed, {summary['errors']} ended in an API error.",
        "",
        f"- Run: {run['date']}",
        f"- Question set: `questions_heldout.json` (sha256 `{run['questions_sha256']}`)",
        f"- Answering models: {', '.join(run['models_used']) or 'none'}",
        f"- Embedding model: `{run['embedding_model']}`; retrieval threshold: {run['score_threshold']}",
        f"- Questions asked again after an API error: {run['retried']}",
        "",
        "| Category | Questions | Passed | Failed | Errors |",
        "| :--- | :---: | :---: | :---: | :---: |",
    ]
    for category, counts in summary["categories"].items():
        lines.append(
            f"| `{category}` | {counts['total']} | {counts['passed']} | {counts['failed']} | {counts['errors']} |"
        )

    missed = [item for item in run["results"] if not item["pass"]]
    lines += ["", "## Questions that did not pass", ""]
    if not missed:
        lines.append("None.")
    for item in missed:
        failed_checks = ", ".join(name for name, ok in item["checks"].items() if not ok)
        lines += [
            f"### `{item['id']}` ({item['outcome']})",
            "",
            f"- Question: {item['details']['question']}",
            f"- Answer: {' '.join(item['details']['answer'].split())}",
            f"- Failed checks: {failed_checks}",
            "",
        ]

    lines += [
        "",
        "## How to read this",
        "",
        "The set is small and was written by the same author as the pipeline, from the same eight fictional",
        "documents. It shows behaviour on unseen wording and facts, not on unseen documents. A question passes",
        "only if found/not-found, expected facts, citations and access checks all hold; scoring is string based.",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the held-out questions.")
    parser.add_argument("--retry-errors", action="store_true", help="Ask again only questions that ended in an error.")
    parser.add_argument("--pause", type=float, default=6.0, help="Seconds between questions, for rate limits.")
    args = parser.parse_args()

    questions: List[Dict[str, Any]] = json.loads(QUESTIONS.read_text(encoding="utf-8"))
    kept: Dict[str, Dict[str, Any]] = {}
    previous: Dict[str, Any] = {}
    if RESULTS.exists():
        previous = json.loads(RESULTS.read_text(encoding="utf-8"))
        if not args.retry_errors:
            sys.exit(f"{RESULTS} already exists. A held-out set is run once; use --retry-errors for API errors.")
        if previous["questions_sha256"] != questions_digest():
            sys.exit("The question set changed since the last run, so its results cannot be merged.")
        kept = {item["id"]: item for item in previous["results"] if item["outcome"] != "ERROR"}

    pending = [item for item in questions if item["id"] not in kept]
    if not pending:
        sys.exit("No question ended in an API error; the recorded results are unchanged.")

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as index_dir:
        # A throwaway store loaded from the committed index, so no local uploads can leak into the run.
        store = VectorStore(persist_directory=index_dir)
        if not ensure_shared_index(store):
            sys.exit("Could not load data/demo_index; check GEMINI_EMBED_MODEL.")

        for number, item in enumerate(pending, start=1):
            scored = score_item(item, ask_item(item, store))
            kept[item["id"]] = scored
            print(f"[{number:2d}/{len(pending)}] {item['id']:<10} {scored['outcome']}", flush=True)
            if number < len(pending):
                time.sleep(args.pause)

    results = [kept[item["id"]] for item in questions]
    run = {
        "date": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()),
        "questions_sha256": questions_digest(),
        "models_used": sorted({r["details"]["model_used"] for r in results if r["details"]["model_used"]}),
        "configured_model": GEMINI_MODEL,
        "embedding_model": GEMINI_EMBED_MODEL,
        "score_threshold": SCORE_THRESHOLD,
        "retried": previous.get("retried", 0) + (len(pending) if previous else 0),
        "summary": summarize_results(results),
        "results": results,
    }
    RESULTS.parent.mkdir(parents=True, exist_ok=True)
    RESULTS.write_text(json.dumps(run, indent=2) + "\n", encoding="utf-8", newline="\n")
    REPORT.write_text(render_report(run), encoding="utf-8", newline="\n")

    summary = run["summary"]
    print(f"\n{summary['passed']}/{summary['total_questions']} passed, {summary['errors']} API errors. See {REPORT}")


if __name__ == "__main__":
    main()
