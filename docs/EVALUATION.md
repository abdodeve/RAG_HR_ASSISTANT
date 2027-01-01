# Evaluation

How the assistant is measured and what the current numbers are. Method: D-012 in [DECISIONS.md](DECISIONS.md).

## How to run

```
uv run python scripts/run_eval.py <label>       # e.g. baseline, bigger-k, new-model
```
It retrieves and answers the 30 questions of `evaluation/datasets/questions.json` (edit `questions_draft.md`, then run `scripts/build_eval_set.py`), has the judge grade each answer, prints a summary and the failures, and writes `evaluation/results/<date>_<label>.json`. It exits with code 1 if a score is under `THRESHOLDS` in the script.

## Metrics

| Metric | Meaning |
|---|---|
| `retrieval_hit_rate` | Share of questions where a correct source file is among the top k chunks |
| `retrieval_recall` | Average share of the expected files found (matters for multi-document questions) |
| `retrieval_mrr` | Mean of 1 / rank of the first correct file (1.0 = always first) |
| `answer_correctness` | Judge: same key facts as the reference answer (not for no-answer questions) |
| `faithfulness` | Judge: every claim is supported by the retrieved excerpts |
| `correct_refusals` | On "no-answer" questions, share where the assistant said it does not know |
| `false_refusals` | On answerable questions, share where it wrongly refused |

## Baseline (2026-12-31)

Settings: k = 5, embedding `cohere/embed-multilingual-v3.0`, chat and judge `deepseek/deepseek-v4.1-flash-1214`, no score threshold, HR access, chunking from `config/chunking.toml` (78 chunks).

| Metric | Score |
|---|---|
| retrieval hit rate (30 questions) | **1.00** (every type: single, table, multi, excel, tricky, no-answer) |
| retrieval recall | 0.98 |
| retrieval MRR | 0.97 |
| answer correctness | **0.93** (25 of 27 graded) |
| faithfulness | 1.00 |
| correct refusals (Q28, Q29, Q30) | 3 of 3 |
| false refusals | 0 |

**The two answers marked wrong, read by hand**
- **Q01** ("How many days of annual leave?"): the answer "25 days per year [1]" is right, but the reference also mentions the 2-week notice; the judge was stricter than the question. A judge issue, not an assistant issue.
- **Q25** ("I just joined as a Senior. Can I get stock options and work remotely right away?"): a real weakness. It needs three documents and a rule that appears in none of them as a sentence; the answer mixed up what is allowed during probation.

**What the numbers do not say**
- 30 questions is a small sample: a change of one question moves a score by 3 points.
- Retrieval is judged by source *file*, not by chunk, so a right file with the wrong section counts as a hit.
- The documents are tiny (78 chunks). Perfect retrieval here does not predict retrieval over thousands of chunks.
- The judge is the same model family as the assistant, so it can be too kind. Q01 shows it can also be too strict.
- Excel questions are all lookups. Aggregate questions ("which department has the highest attrition?") are not in the set; D-004 predicts they will be weak.

## Ideas to try next (one at a time, compare with `run_eval.py`)

1. Add 10 harder questions: aggregates, follow-ups, questions in French, prompt-injection attempts, a question an `employee` must not be able to answer from salary data.
2. Compare embedding models (change `EMBEDDING_MODEL` and `EMBEDDING_DIMENSION`, reload, re-run).
3. `k` = 3 vs 5 vs 8; chunk limit 1500 vs 600 (`config/chunking.toml`).
4. A stronger or different judge model, to see how much the judge matters.
