"""Offline checks that the held-out answer key agrees with the sample documents."""

import json
from pathlib import Path

import pytest

from eval.scoring import STAFF_ONLY_DOCUMENTS, normalize
from src.loaders import load_file

ROOT = Path(__file__).resolve().parent.parent


def _load(name):
    return json.loads((ROOT / "eval" / name).read_text(encoding="utf-8"))


HELDOUT = _load("questions_heldout.json")


@pytest.fixture(scope="module")
def corpus():
    documents = {}
    for path in (ROOT / "data" / "sample_docs").iterdir():
        if path.suffix in (".pdf", ".docx", ".txt"):
            documents[path.name] = normalize(" ".join(unit.text for unit in load_file(path)))
    return documents


def test_held_out_questions_are_not_in_the_development_sets():
    seen = {normalize(q["question"]) for f in ("questions.json", "questions_supplement.json") for q in _load(f)}
    questions = [normalize(q["question"]) for q in HELDOUT]

    assert len(set(questions)) == len(questions)
    assert not seen.intersection(questions)
    assert len({q["id"] for q in HELDOUT}) == len(HELDOUT)


@pytest.mark.parametrize("item", [q for q in HELDOUT if q["expected_found"]], ids=lambda q: q["id"])
def test_expected_facts_appear_in_a_document_the_audience_can_read(item, corpus):
    readable = [
        name for name in item["expected_citations"]
        if item["audience"] == "staff" or name not in STAFF_ONLY_DOCUMENTS
    ]
    assert readable == item["expected_citations"]

    for fact in item["expected_facts"]:
        alternatives = [normalize(alternative) for alternative in fact.split("|")]
        assert any(a in corpus[name] for a in alternatives for name in readable), fact


@pytest.mark.parametrize(
    "item",
    [q for q in HELDOUT if q["audience"] == "client" and q["forbidden_strings"]],
    ids=lambda q: q["id"],
)
def test_forbidden_strings_exist_only_in_staff_documents(item, corpus):
    for text in item["forbidden_strings"]:
        holders = {name for name, body in corpus.items() if normalize(text) in body}
        assert holders, f"{text!r} is in no document, so the check could never fail"
        assert holders <= STAFF_ONLY_DOCUMENTS, f"{text!r} also appears in a client document"
