# SponsorScope API image. UNTESTED: Docker was not installed on the build machine (see PROGRESS.md).
# Data and the index are mounted at runtime; they are never baked into the image.
FROM python:3.11-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
COPY requirements.txt pyproject.toml ./
COPY src ./src
COPY prompts ./prompts
RUN pip install --no-cache-dir -r requirements.txt && pip install --no-cache-dir -e . --no-deps
# Mount data/ (DuckDB, index) at /app/data; pass GEMINI_API_KEY with --env-file if available.
EXPOSE 8000
HEALTHCHECK CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"
CMD ["uvicorn", "sponsorscope.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
