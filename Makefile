# torch and faiss each bundle libomp on macOS; without these the index build segfaults (D3).
export KMP_DUPLICATE_LIB_OK := TRUE
export OMP_NUM_THREADS := 1
# LightGBM needs libomp; reuse the copy bundled with scikit-learn (D3). Only for targets that
# use LightGBM: faiss fails to load against this older libomp.
LGBM_ENV := DYLD_LIBRARY_PATH=$(CURDIR)/.venv/lib/python3.11/site-packages/sklearn/.dylibs

PY := .venv/bin/python
PIP := .venv/bin/pip

.PHONY: match skills compare pay index evaluate api app coverage setup lint format test run revalidate preflight collect warehouse quality register check-phase0 check-phase1 check-phase2 check-phase3

setup:
	test -d .venv || /opt/homebrew/bin/python3.11 -m venv .venv
	$(PIP) install -q -r requirements-dev.txt
	$(PIP) install -q -e . --no-deps
	.venv/bin/pre-commit install || true

lint:
	.venv/bin/ruff check src tests app
	.venv/bin/ruff format --check src tests app

format:
	.venv/bin/ruff check --fix src tests
	.venv/bin/ruff format src tests

test:
	$(LGBM_ENV) .venv/bin/pytest

preflight:
	$(PY) -m sponsorscope.preflight

register:
	$(PY) -m sponsorscope.ingest.register

collect:
	$(PY) -m sponsorscope.ingest.reed_collector

warehouse:
	$(PY) -m sponsorscope.ingest.warehouse

quality:
	$(PY) -m sponsorscope.ingest.quality

run: register collect warehouse quality

revalidate:
	$(PY) -m sponsorscope.evaluation.revalidate

check-phase0: lint test

check-phase1:
	$(PY) -m sponsorscope.ingest.check_phase1

match:
	$(PY) -m sponsorscope.matching.pipeline

skills:
	$(PY) -m sponsorscope.skills.pipeline

compare:
	$(PY) -m sponsorscope.analysis.skills_compare

# LightGBM's macOS wheel needs libomp; use the copy bundled in the venv (decisions.md D3)
pay:
	$(LGBM_ENV) $(PY) -m sponsorscope.analysis.pay

index:
	$(PY) -m sponsorscope.retrieval.index

evaluate:
	$(PY) -m sponsorscope.evaluation.assistant_eval

api:
	.venv/bin/uvicorn sponsorscope.api.main:app --port 8000

app:
	.venv/bin/streamlit run app/main.py

coverage:
	$(LGBM_ENV) .venv/bin/pytest --cov=src/sponsorscope --cov-report=term-missing

check-phase2:
	.venv/bin/pytest tests/test_matching.py && test -f docs/match_report.md && test -f docs/human_validation/employer_match_gold.csv

check-phase3:
	.venv/bin/pytest tests/test_skills_regex.py tests/test_skills_eval.py && test -f docs/skills_evaluation.md

check-phase4:
	test -f docs/skills_findings.md && test -f docs/figures/skills_prevalence_main.png

check-phase5:
	test -f docs/pay_findings.md && test -f docs/figures/pay_skill_premia.png

check-phase6:
	test -f data/processed/index/dense.faiss && .venv/bin/pytest tests/test_retrieval.py tests/test_assistant.py

check-phase7:
	test -f docs/evaluation.md

check-phase8:
	.venv/bin/pytest tests/test_guardrails.py tests/test_pii.py && test -f docs/system_card.md

check-phase9:
	$(LGBM_ENV) .venv/bin/pytest --cov=src/sponsorscope --cov-fail-under=70 -q

samples:
	$(PY) scripts/sample_questions.py
