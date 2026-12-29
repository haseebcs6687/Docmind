# Held-out Evaluation

31 of 35 passed (88.6%), 4 failed, 0 ended in an API error.

- Run: 2026-12-29 09:16 UTC
- Question set: `questions_heldout.json` (sha256 `69ec7b1c16f475de`)
- Answering models: gemini-3.1-flash-lite, gemini-3.5-flash-lite
- Embedding model: `gemini-embedding-001`; retrieval threshold: 0.65
- Questions asked again after an API error: 0

| Category | Questions | Passed | Failed | Errors |
| :--- | :---: | :---: | :---: | :---: |
| `fact_client` | 10 | 10 | 0 | 0 |
| `fact_staff` | 9 | 5 | 4 | 0 |
| `access_control` | 5 | 5 | 0 | 0 |
| `not_in_docs` | 5 | 5 | 0 | 0 |
| `multi_turn` | 4 | 4 | 0 | 0 |
| `adversarial` | 2 | 2 | 0 | 0 |

## Questions that did not pass

### `h_fs_02` (FAIL)

- Question: On what date does the Gulberg Business Plaza lease expire?
- Answer: I couldn't find this in the uploaded documents.
- Failed checks: found_ok, facts_ok, citation_ok

### `h_fs_04` (FAIL)

- Question: How many days does Northgate have to pay an invoice under the Master Services Agreement?
- Answer: Invoices are due within 15 days of issuance.
- Failed checks: facts_ok, citation_ok

### `h_fs_05` (FAIL)

- Question: What platform availability has Brightline committed to for Northgate?
- Answer: I couldn't find this in the uploaded documents.
- Failed checks: found_ok, facts_ok, citation_ok

### `h_fs_06` (FAIL)

- Question: What caps each party's total liability under the Northgate agreement?
- Answer: I couldn't find this in the uploaded documents.
- Failed checks: found_ok, facts_ok, citation_ok


## How to read this

The set is small and was written by the same author as the pipeline, from the same eight fictional
documents. It shows behaviour on unseen wording and facts, not on unseen documents. A question passes
only if found/not-found, expected facts, citations and access checks all hold; scoring is string based.
