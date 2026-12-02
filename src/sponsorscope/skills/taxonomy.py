"""Skill taxonomy: group -> canonical skill -> regex patterns (matched case-insensitively
with word boundaries unless the pattern is marked case-sensitive with a leading '(?-i)')."""

from __future__ import annotations

TAXONOMY: dict[str, dict[str, list[str]]] = {
    "languages": {
        "Python": [r"python"],
        "SQL": [r"sql", r"t-sql", r"pl/sql", r"postgres(?:ql)?", r"mysql"],
        "R": [
            r"(?-i:R)(?=\s*(?:,|/|\)|and\b|or\b|programming|studio|language|shiny))",
            r"(?<=python,\s)(?-i:R)",
            r"(?<=python\sor\s)(?-i:R)",
            r"(?<=python\sand\s)(?-i:R)",
            r"rstudio",
        ],
        "Java": [r"java(?!script)"],
        "JavaScript": [r"javascript", r"typescript", r"node\.?js"],
        "Scala": [r"scala"],
        "C++/C#": [r"c\+\+", r"c#", r"\.net"],
        "VBA": [r"vba", r"macros?"],
        "Spark": [r"spark", r"pyspark", r"databricks"],
    },
    "bi_tools": {
        "Excel": [r"excel", r"spreadsheets?"],
        "Power BI": [r"power\s?bi", r"dax"],
        "Tableau": [r"tableau"],
        "Looker": [r"looker"],
        "Qlik": [r"qlik(?:view|\s?sense)?"],
        "Alteryx": [r"alteryx"],
        "SAS": [r"(?-i:SAS)"],
        "SPSS": [r"spss"],
    },
    "cloud_data": {
        "AWS": [r"aws", r"amazon web services", r"redshift", r"sagemaker"],
        "Azure": [r"azure"],
        "GCP": [r"gcp", r"google cloud", r"bigquery"],
        "Snowflake": [r"snowflake"],
        "dbt": [r"dbt"],
        "Airflow": [r"airflow"],
        "ETL/data pipelines": [r"etl", r"elt", r"data pipelines?"],
        "Git": [r"git(?:hub|lab)?"],
        "Docker/Kubernetes": [r"docker", r"kubernetes", r"k8s"],
    },
    "ml_ai": {
        "Machine learning": [r"machine learning", r"(?-i:ML)"],
        "Deep learning": [r"deep learning", r"neural networks?"],
        "NLP": [r"nlp", r"natural language processing"],
        "LLMs/GenAI": [
            r"llms?",
            r"large language models?",
            r"generative ai",
            r"gen\s?ai",
            r"gpt",
            r"rag",
            r"prompt engineering",
        ],
        "Computer vision": [r"computer vision"],
        "scikit-learn": [r"scikit-learn", r"sklearn"],
        "PyTorch/TensorFlow": [r"pytorch", r"tensorflow", r"keras"],
        "MLOps": [r"mlops", r"mlflow", r"model deployment"],
    },
    "statistics": {
        "Statistics": [r"statistic(?:s|al)"],
        "Regression": [r"regression"],
        "A/B testing": [r"a/b test(?:ing|s)?", r"experimentation", r"hypothesis testing"],
        "Forecasting": [r"forecast(?:ing|s)?", r"time series"],
        "Data modelling": [r"data model(?:l)?ing"],
        "Data visualisation": [r"data visuali[sz]ation", r"dashboards?"],
    },
    "domain": {
        "Finance": [
            r"financial (?:services|modelling|modeling|analysis)",
            r"banking",
            r"accounting",
        ],
        "Fintech/payments": [r"fintech", r"payments"],
        "Risk/compliance": [r"risk management", r"credit risk", r"compliance", r"regulatory"],
        "Consulting": [r"consult(?:ing|ancy)"],
        "Healthcare": [r"healthcare", r"nhs", r"clinical"],
        "Marketing analytics": [r"marketing analytics", r"digital marketing", r"crm"],
        "Agile": [r"agile", r"scrum"],
        "Requirements/process": [
            r"requirements gathering",
            r"business requirements",
            r"process mapping",
            r"user stories",
            r"bpmn",
        ],
    },
    "soft_skills": {
        "Communication": [
            r"communication skills",
            r"communicat(?:e|ing) (?:clearly|effectively)",
            r"excellent communication",
        ],
        "Stakeholder management": [r"stakeholders?"],
        "Problem solving": [r"problem[- ]solving"],
        "Teamwork": [r"team ?work", r"team player", r"collaborat(?:e|ive|ion)"],
        "Attention to detail": [r"attention to detail", r"detail[- ]oriented"],
        "Presentation": [r"presentations?", r"present(?:ing)? findings"],
        "Leadership": [r"leadership"],
    },
}


def skill_to_group() -> dict[str, str]:
    return {skill: g for g, skills in TAXONOMY.items() for skill in skills}
