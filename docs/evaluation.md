# Phase 7: Assistant evaluation

Generated 2026-12-03 18:27 UTC by `make evaluate`. Answer modes: computed 21, extractive 18, llm 1 (LLM `gemini-3.5-flash-lite`; `extractive` means no LLM answer, e.g. quota used up). Refusal threshold: rerank logit < 0.0.

**All metrics in this file are silver-label estimates.** The golden set was generated from the data by templates (data/eval/golden_silver.json). Reference numbers come from an independent pandas computation.

## Retrieval (30 lookup queries, silver relevance = the source ad)

| configuration | Recall@5 | Recall@10 | MRR | median latency |
|---|---:|---:|---:|---:|
| hybrid + rerank | 0.97 | 1.00 | 0.94 | 1.14s |
| hybrid, no rerank | 1.00 | 1.00 | 0.86 | 0.04s |
| dense + rerank | 0.97 | 1.00 | 0.96 | 1.14s |
| dense, no rerank | 1.00 | 1.00 | 0.92 | 0.01s |
| bm25, no rerank | 0.97 | 0.97 | 0.89 | 0.03s |

## End to end (40 questions)

| type | n | correct |
|---|---:|---:|
| aggregate | 10 | 100% |
| comparison | 10 | 100% |
| lookup | 10 | 90% |
| unanswerable | 10 | 60% |
| **all** | 40 | 88% |

- Refusal precision (refused questions that were truly unanswerable): 100% of 6 refusals
- Refusal recall (unanswerable questions refused): 60%
- Latency: median 0.00s, p90 4.00s
- LLM use during this run: 0 calls, 0 input and 0 output tokens (cached calls are not counted)

## Faithfulness and citation accuracy (LLM judge, silver)

LLM judge not run: LLM daily quota exhausted.

## Failures

- [lookup] Find the AI Data Engineer role at Capgemini in Birmingham that mentions AWS. -> Most relevant adverts (LLM quota used up): [1] AI Data Engineer, Capgemini; [2] AI Data Engineer, Capgemini; [3] AWS API Engineer / Data Architect, Capgemini; [
- [unanswerable] What is the Skilled Worker visa application fee? -> Most relevant adverts (LLM quota used up): [1] Senior Business Analyst, Inspire People; [2] Senior Business Analyst, Inspire People; [3] Senior Business Analyst
- [unanswerable] What bonus does the data analyst role at a Tokyo office pay? -> Most relevant adverts (LLM quota used up): [1] Data Analyst, BOSS Professional Services LTD; [2] Reward Analyst, Hays Specialist Recruitment Limited; [3] Data A
- [unanswerable] Which employer has the best work-life balance according to staff reviews? -> Most relevant adverts (LLM quota used up): [1] Senior/Managing Consultant - Energy Transition & Utilities, Capgemini; [2] Data Science  & AI Senior Consultant, 
- [unanswerable] What is the average salary for data analysts in Paris? -> Computed over direct-employer ads (one snapshot of Reed.co.uk): all: median advertised salary £50,000 (n = 106 ads with a disclosed salary).

## Limitations

- Lookup questions name the employer and title, so they are easier than real user questions, and retrieval scores are optimistic.
- Aggregate and comparison questions are answered by a computed-statistics route, so their accuracy mostly tests question routing and parsing.
- 10 questions per type: each percentage carries about ±30 points of sampling error.
