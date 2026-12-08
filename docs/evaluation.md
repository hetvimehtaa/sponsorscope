# Phase 7: Assistant evaluation

Generated 2026-12-08 01:07 UTC by `make evaluate`. Answer modes: computed 21, llm 13, extractive 6 (LLM `gemini-3.5-flash-lite`; `extractive` means no LLM answer, e.g. quota used up). Refusal threshold: rerank logit < 0.0.

**All metrics in this file are silver-label estimates.** The golden set was generated from the data by templates (data/eval/golden_silver.json). Reference numbers come from an independent pandas computation.

## Retrieval (30 lookup queries, silver relevance = the source ad)

| configuration | Recall@5 | Recall@10 | MRR | median latency |
|---|---:|---:|---:|---:|
| hybrid + rerank | 0.97 | 1.00 | 0.92 | 1.19s |
| hybrid, no rerank | 1.00 | 1.00 | 0.87 | 0.04s |
| dense + rerank | 0.97 | 1.00 | 0.94 | 1.10s |
| dense, no rerank | 1.00 | 1.00 | 0.92 | 0.01s |
| bm25, no rerank | 0.97 | 0.97 | 0.88 | 0.03s |

## End to end (40 questions)

| type | n | correct |
|---|---:|---:|
| aggregate | 10 | 100% |
| comparison | 10 | 100% |
| lookup | 10 | 70% |
| unanswerable | 10 | 90% |
| **all** | 40 | 90% |

- Refusal precision (refused questions that were truly unanswerable): 82% of 11 refusals
- Refusal recall (unanswerable questions refused): 90%
- Latency: median 0.00s, p90 4.06s
- LLM use during this run: 12 calls, 17,150 input and 927 output tokens (cached calls are not counted)

## Faithfulness and citation accuracy (LLM judge, silver)

- Judged answers: 8
- Faithful: 88%
- Citations correct: 88%
- Answers the question: 100%
- The judge is the same model family as the generator, so it is likely lenient. Validate it with `docs/human_validation/judge_gold.csv` (20 answers).

## Failures

- [lookup] Find the ICT Service Desk Analyst role at Liberty Group in Liverpool that mentions Attention to detail. -> REFUSED: The model found the evidence insufficient.
- [lookup] Find the Rates Risk Middle Office Analyst role at JPMorgan Chase & Co. in Bournemouth that mentions Attention to detail. -> REFUSED: The model found the evidence insufficient.
- [lookup] Find the AI Data Engineer role at Capgemini in Birmingham that mentions AWS. -> Capgemini in Birmingham offers AI Data Engineer roles which mention working across AWS, Azure, and GCP, as well as data platforms such as Databricks and Snowfla
- [unanswerable] What is the average salary for data analysts in Paris? -> Computed over direct-employer ads (one snapshot of Reed.co.uk): all: median advertised salary £50,000 (n = 106 ads with a disclosed salary).

## Limitations

- Lookup questions name the employer and title, so they are easier than real user questions, and retrieval scores are optimistic.
- Aggregate and comparison questions are answered by a computed-statistics route, so their accuracy mostly tests question routing and parsing.
- 10 questions per type: each percentage carries about ±30 points of sampling error.
