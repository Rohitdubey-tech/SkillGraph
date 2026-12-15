"""SYNTHETIC demo corpus generator (clearly labelled: source='synthetic-demo-v1').

Used only when no real dataset has been placed in ml/datasets/raw/. Produces
free-text job descriptions (with HTML noise, synonyms and varied phrasing) for
Jan 2024 - Nov 2026. The NLP pipeline must *extract* skills from this text; the
generator's own labels are written separately to
`processed/synthetic_ground_truth.json` purely to evaluate the extractor.

Simulated market dynamics (documented so nobody mistakes them for findings
about the real market):
  * GenAI skills follow logistic adoption curves with staggered midpoints
    (Prompt Engineering early and plateauing; RAG/Vector DBs mid; LLMOps,
    AI Agents, MCP late).
  * Cloud-native, lakehouse and platform skills grow linearly.
  * Legacy stacks (Hadoop, Pig, AngularJS, jQuery, SVN, SAS ...) decline.
  * Posting volume has yearly seasonality (Q1 / Sep-Oct peaks, Jul / Dec dips).
  * Skill prerequisites are encoded as conditional co-mentions
    (e.g. Pandas -> Python), which the co-occurrence graph should recover.
"""
from __future__ import annotations

import json
import math
import random
from datetime import date, timedelta

import numpy as np

from ml.config import PROCESSED_DIR

SOURCE = "synthetic-demo-v1"
START = date(2024, 1, 1)
N_MONTHS = 35  # Jan 2024 .. Nov 2026 (last complete month before "today")

# --------------------------------------------------------------- dynamics
def logistic(t: float, mid: float, k: float = 10.0, floor: float = 0.04) -> float:
    return floor + (1 - floor) / (1 + math.exp(-k * (t - mid)))


def trend_multiplier(skill: str, t: float) -> float:
    """Multiplier on a role's base probability at normalised time t in [0, 1]."""
    genai_mid = {
        "Prompt Engineering": 0.05, "LLM APIs": 0.10, "LangChain": 0.25, "Generative AI": 0.10,
        "Large Language Models": 0.12, "Embeddings": 0.35, "RAG": 0.40, "Vector Databases": 0.42,
        "LlamaIndex": 0.50, "LLM Fine-tuning": 0.45, "LLMOps": 0.62, "LLM Evaluation": 0.68,
        "AI Agents": 0.72, "Model Context Protocol": 0.86, "Azure OpenAI": 0.45, "Vertex AI": 0.50,
    }
    if skill in genai_mid:
        m = logistic(t, genai_mid[skill])
        if skill == "Prompt Engineering":  # hype cools as it becomes table stakes
            m *= 1 - 0.35 * max(0.0, t - 0.45)
        if skill == "LangChain":
            m *= 1 - 0.30 * max(0.0, t - 0.55)
        return m
    growing = {
        "Kubernetes": 0.35, "MLOps": 0.6, "dbt": 0.7, "Snowflake": 0.4, "Databricks": 0.6, "Terraform": 0.4,
        "Rust": 0.8, "TypeScript": 0.4, "FastAPI": 0.6, "Lakehouse": 0.9, "Data Quality": 0.5,
        "Observability": 0.5, "Zero Trust": 0.8, "DevSecOps": 0.7, "Cloud Security": 0.6, "Next.js": 0.6,
        "Go": 0.35, "PyTorch": 0.45, "Power BI": 0.3, "GitOps": 0.7, "Data Governance": 0.5,
        "Apache Airflow": 0.3, "GitHub Actions": 0.5, "Stream Processing": 0.4, "Hugging Face": 0.6,
        "Site Reliability Engineering": 0.3, "Tailwind CSS": 0.6,
    }
    if skill in growing:
        return 1 + growing[skill] * (t - 0.5) * 1.4
    declining = {
        "Hadoop": 0.75, "Hive": 0.6, "Apache Pig": 0.85, "jQuery": 0.7, "AngularJS": 0.85, "SVN": 0.8,
        "Perl": 0.7, "Puppet/Chef": 0.65, "SAS": 0.55, "SPSS": 0.6, "Informatica/SSIS": 0.5,
        "Oracle Database": 0.35, "Jenkins": 0.35, "PHP": 0.3, "Keras": 0.5, "TensorFlow": 0.35,
        "Tableau": 0.15, "MATLAB": 0.4, "Qlik": 0.5, "Excel": 0.12,
    }
    if skill in declining:
        return max(0.08, 1 - declining[skill] * t)
    return 1.0


# ------------------------------------------------------------------ roles
# role -> (share at t=0, share at t=1, core{skill:p}, optional{skill:p})
ROLES: dict[str, dict] = {
    "Data Scientist": dict(w0=0.15, w1=0.13, core={
        "Python": 0.93, "SQL": 0.78, "Statistics": 0.72, "Machine Learning": 0.88, "Pandas": 0.62, "NumPy": 0.48,
        "Scikit-learn": 0.55, "Data Analysis": 0.4, "Communication": 0.6, "Model Evaluation": 0.32,
        "Feature Engineering": 0.3, "A/B Testing": 0.3, "Probability": 0.25},
        optional={"Deep Learning": 0.35, "PyTorch": 0.25, "TensorFlow": 0.25, "R": 0.3, "Tableau": 0.18,
                  "Power BI": 0.15, "Apache Spark": 0.22, "AWS": 0.22, "NLP": 0.22, "Time Series Analysis": 0.2,
                  "Gradient Boosting": 0.22, "MLOps": 0.15, "Large Language Models": 0.30, "Generative AI": 0.3,
                  "Docker": 0.12, "Git": 0.3, "Jupyter": 0.2, "SAS": 0.12, "Bayesian Methods": 0.1,
                  "Data Visualization": 0.3, "Matplotlib": 0.18, "Stakeholder Management": 0.25,
                  "Recommender Systems": 0.08, "Computer Vision": 0.1, "Problem Solving": 0.35,
                  "Business Acumen": 0.2, "RAG": 0.12, "Hugging Face": 0.1, "SPSS": 0.06}),
    "Data Analyst": dict(w0=0.17, w1=0.15, core={
        "SQL": 0.92, "Excel": 0.72, "Data Analysis": 0.8, "Data Visualization": 0.6, "Communication": 0.6,
        "Statistics": 0.42},
        optional={"Power BI": 0.45, "Tableau": 0.45, "Python": 0.5, "Pandas": 0.2, "Looker": 0.12, "R": 0.15,
                  "Stakeholder Management": 0.35, "Data Storytelling": 0.2, "Google Analytics": 0.12,
                  "A/B Testing": 0.15, "BigQuery": 0.12, "Snowflake": 0.12, "dbt": 0.08, "Qlik": 0.06,
                  "SAS": 0.08, "Business Intelligence": 0.25, "Critical Thinking": 0.25, "Problem Solving": 0.3,
                  "Data Modeling": 0.1, "Business Acumen": 0.25, "Generative AI": 0.08, "SPSS": 0.06,
                  "Attention": 0}),
    "ML Engineer": dict(w0=0.11, w1=0.12, core={
        "Python": 0.95, "Machine Learning": 0.85, "PyTorch": 0.5, "TensorFlow": 0.4, "MLOps": 0.5,
        "Docker": 0.5, "Deep Learning": 0.55, "Model Evaluation": 0.25, "Git": 0.35},
        optional={"Kubernetes": 0.35, "AWS": 0.4, "GCP": 0.18, "Scikit-learn": 0.35, "MLflow": 0.25,
                  "Apache Spark": 0.2, "Amazon SageMaker": 0.15, "Kubeflow": 0.1, "Large Language Models": 0.35,
                  "NLP": 0.25, "Computer Vision": 0.2, "Feature Engineering": 0.2, "CI/CD": 0.25,
                  "Hugging Face": 0.25, "SQL": 0.35, "C++": 0.12, "Distributed Systems": 0.15, "Keras": 0.12,
                  "Apache Airflow": 0.12, "FastAPI": 0.15, "LLM Fine-tuning": 0.25, "LLMOps": 0.25,
                  "Vertex AI": 0.08, "Pandas": 0.25, "NumPy": 0.25, "Collaboration": 0.3, "Recommender Systems": 0.1,
                  "Gradient Boosting": 0.12, "Linear Algebra": 0.1}),
    "AI Engineer": dict(w0=0.03, w1=0.13, core={
        "Python": 0.95, "Large Language Models": 0.85, "Generative AI": 0.7, "RAG": 0.65, "LLM APIs": 0.55,
        "Prompt Engineering": 0.45, "Vector Databases": 0.5},
        optional={"LangChain": 0.5, "LlamaIndex": 0.25, "Embeddings": 0.4, "AI Agents": 0.55, "LLMOps": 0.4,
                  "LLM Evaluation": 0.4, "LLM Fine-tuning": 0.3, "FastAPI": 0.35, "Docker": 0.35,
                  "Hugging Face": 0.3, "PyTorch": 0.3, "AWS": 0.3, "Azure OpenAI": 0.2, "Vertex AI": 0.12,
                  "Model Context Protocol": 0.4, "TypeScript": 0.2, "Kubernetes": 0.15, "NLP": 0.25,
                  "Machine Learning": 0.4, "REST APIs": 0.3, "Git": 0.25, "PostgreSQL": 0.15,
                  "Communication": 0.3, "MLOps": 0.2, "Deep Learning": 0.2}),
    "Data Engineer": dict(w0=0.13, w1=0.13, core={
        "SQL": 0.92, "Python": 0.85, "ETL/ELT": 0.75, "Apache Spark": 0.55, "Apache Airflow": 0.42,
        "Data Modeling": 0.4, "Data Warehousing": 0.38},
        optional={"AWS": 0.45, "Azure": 0.25, "GCP": 0.2, "Snowflake": 0.35, "Databricks": 0.3, "dbt": 0.3,
                  "Apache Kafka": 0.3, "Scala": 0.15, "Hadoop": 0.3, "Hive": 0.2, "Docker": 0.2,
                  "Kubernetes": 0.1, "BigQuery": 0.18, "Redshift": 0.18, "Lakehouse": 0.2, "Data Quality": 0.25,
                  "Data Governance": 0.15, "Stream Processing": 0.2, "PostgreSQL": 0.2, "NoSQL": 0.15,
                  "Terraform": 0.1, "Git": 0.3, "CI/CD": 0.15, "Informatica/SSIS": 0.12, "Apache Flink": 0.06,
                  "Apache Pig": 0.06, "Java": 0.12, "Collaboration": 0.25, "Linux": 0.15,
                  "Generative AI": 0.06, "Vector Databases": 0.06}),
    "Software Engineer": dict(w0=0.21, w1=0.17, core={
        "Data Structures & Algorithms": 0.4, "Git": 0.5, "REST APIs": 0.45, "System Design": 0.3,
        "Automated Testing": 0.35, "Problem Solving": 0.4},
        optional={"Java": 0.38, "Python": 0.4, "JavaScript": 0.42, "TypeScript": 0.3, "React": 0.32,
                  "Node.js": 0.25, "Spring Boot": 0.2, "Go": 0.12, "C++": 0.12, "C#": 0.12, ".NET": 0.1,
                  "SQL": 0.4, "PostgreSQL": 0.2, "MySQL": 0.15, "MongoDB": 0.15, "Redis": 0.12, "AWS": 0.3,
                  "Docker": 0.3, "Kubernetes": 0.15, "Microservices": 0.25, "Agile & Scrum": 0.3,
                  "HTML/CSS": 0.2, "Angular": 0.12, "Vue.js": 0.08, "Next.js": 0.1, "Django": 0.08,
                  "Flask": 0.06, "GraphQL": 0.08, "Distributed Systems": 0.12, "CI/CD": 0.22, "jQuery": 0.08,
                  "AngularJS": 0.05, "PHP": 0.07, "Rust": 0.05, "Kotlin": 0.06, "Linux": 0.15,
                  "Communication": 0.35, "Collaboration": 0.3, "Large Language Models": 0.08,
                  "LLM APIs": 0.06, "Redux": 0.08, "Tailwind CSS": 0.05, "SVN": 0.04, "Mobile Development": 0.06,
                  "Ruby": 0.04, "FastAPI": 0.05, "Perl": 0.02, "gRPC": 0.05}),
    "DevOps Engineer": dict(w0=0.09, w1=0.09, core={
        "Linux": 0.65, "Docker": 0.75, "Kubernetes": 0.65, "CI/CD": 0.72, "AWS": 0.6, "Terraform": 0.48,
        "Bash": 0.4},
        optional={"Azure": 0.25, "GCP": 0.15, "Ansible": 0.3, "Jenkins": 0.35, "GitHub Actions": 0.25,
                  "Helm": 0.25, "Observability": 0.35, "Python": 0.4, "Go": 0.12, "GitOps": 0.15,
                  "Site Reliability Engineering": 0.2, "Puppet/Chef": 0.12, "Git": 0.35, "DevSecOps": 0.12,
                  "Cloud Architecture": 0.15, "Networking": 0, "Serverless": 0.12, "Network Security": 0.08,
                  "Collaboration": 0.25, "Problem Solving": 0.25, "Microservices": 0.12, "Cloud Security": 0.08,
                  "LLMOps": 0.03, "MLOps": 0.05}),
    "Cloud Engineer": dict(w0=0.05, w1=0.05, core={
        "AWS": 0.7, "Cloud Architecture": 0.5, "Terraform": 0.45, "Linux": 0.45, "Networking": 0},
        optional={"Azure": 0.4, "GCP": 0.3, "Kubernetes": 0.35, "Docker": 0.4, "Serverless": 0.3,
                  "Python": 0.3, "IAM": 0.3, "Cloud Security": 0.25, "CI/CD": 0.3, "Observability": 0.2,
                  "Network Security": 0.2, "Bash": 0.2, "Ansible": 0.15, "DynamoDB": 0.08,
                  "Communication": 0.25, "Azure OpenAI": 0.04}),
    "Security Engineer": dict(w0=0.04, w1=0.05, core={
        "Cybersecurity": 0.75, "Network Security": 0.5, "Vulnerability Management": 0.42, "SIEM": 0.38,
        "Incident Response": 0.4},
        optional={"Penetration Testing": 0.3, "Cloud Security": 0.35, "IAM": 0.35, "Zero Trust": 0.2,
                  "DevSecOps": 0.2, "Threat Modeling": 0.25, "Security Compliance": 0.35, "Python": 0.35,
                  "Linux": 0.35, "AWS": 0.25, "Azure": 0.15, "Bash": 0.15, "Kubernetes": 0.08,
                  "Communication": 0.3, "Problem Solving": 0.25, "LLM Evaluation": 0.03}),
    "BI Developer": dict(w0=0.04, w1=0.04, core={
        "SQL": 0.88, "Power BI": 0.6, "Business Intelligence": 0.55, "Data Modeling": 0.45,
        "Data Visualization": 0.45},
        optional={"Tableau": 0.4, "Excel": 0.35, "Looker": 0.15, "Qlik": 0.12, "SQL Server": 0.3,
                  "Data Warehousing": 0.35, "Snowflake": 0.15, "dbt": 0.1, "Python": 0.2,
                  "Informatica/SSIS": 0.18, "Oracle Database": 0.12, "Azure": 0.15,
                  "Stakeholder Management": 0.3, "Data Storytelling": 0.15, "Communication": 0.3}),
}

# prerequisite co-mentions: if B sampled, add A with prob p
IMPLIES: dict[str, list[tuple[str, float]]] = {
    "Pandas": [("Python", 0.92)], "NumPy": [("Python", 0.92)], "Scikit-learn": [("Python", 0.9), ("Machine Learning", 0.6)],
    "PyTorch": [("Python", 0.9), ("Deep Learning", 0.55)], "TensorFlow": [("Python", 0.85), ("Deep Learning", 0.5)],
    "Keras": [("TensorFlow", 0.6)], "LangChain": [("Python", 0.85), ("Large Language Models", 0.8)],
    "LlamaIndex": [("RAG", 0.7)], "RAG": [("Large Language Models", 0.85), ("Vector Databases", 0.45)],
    "Vector Databases": [("Embeddings", 0.45)], "LLMOps": [("MLOps", 0.35), ("Large Language Models", 0.8)],
    "AI Agents": [("Large Language Models", 0.8)], "Model Context Protocol": [("AI Agents", 0.6)],
    "LLM Fine-tuning": [("PyTorch", 0.5), ("Hugging Face", 0.4)], "Kubernetes": [("Docker", 0.75)],
    "Helm": [("Kubernetes", 0.9)], "GitOps": [("Kubernetes", 0.7)], "dbt": [("SQL", 0.9)],
    "Apache Airflow": [("Python", 0.7)], "Apache Spark": [("Python", 0.55)], "Databricks": [("Apache Spark", 0.7)],
    "Hive": [("Hadoop", 0.7)], "Apache Pig": [("Hadoop", 0.85)], "Next.js": [("React", 0.9)],
    "React": [("JavaScript", 0.55)], "Redux": [("React", 0.95)], "TypeScript": [("JavaScript", 0.4)],
    "Django": [("Python", 0.9)], "Flask": [("Python", 0.9)], "FastAPI": [("Python", 0.9)],
    "Spring Boot": [("Java", 0.92)], ".NET": [("C#", 0.7)], "Express.js": [("Node.js", 0.9)],
    "Terraform": [("AWS", 0.45)], "Amazon SageMaker": [("AWS", 0.9)], "Vertex AI": [("GCP", 0.85)],
    "Azure OpenAI": [("Azure", 0.85)], "MLflow": [("MLOps", 0.6)], "Power BI": [("Excel", 0.3)],
    "Tableau": [("SQL", 0.5)], "Gradient Boosting": [("Machine Learning", 0.7)], "Deep Learning": [("Machine Learning", 0.6)],
    "Snowflake": [("SQL", 0.8)], "BigQuery": [("SQL", 0.8)], "Matplotlib": [("Python", 0.9)],
    "Hugging Face": [("Python", 0.8), ("NLP", 0.3)], "DevSecOps": [("CI/CD", 0.6)], "Zero Trust": [("IAM", 0.5)],
    "Lakehouse": [("Apache Spark", 0.4)], "Kubeflow": [("Kubernetes", 0.9)], "Stream Processing": [("Apache Kafka", 0.6)],
    "Apache Flink": [("Stream Processing", 0.7)], "Embeddings": [("Large Language Models", 0.5)],
}

# --------------------------------------------------------- surface forms
SURFACE: dict[str, list[str]] = {
    "Python": ["Python", "Python", "Python 3", "python programming"], "SQL": ["SQL", "SQL", "T-SQL", "advanced SQL queries"],
    "JavaScript": ["JavaScript", "JavaScript", "JS", "ES6"], "Machine Learning": ["machine learning", "Machine Learning", "ML", "ML models"],
    "Deep Learning": ["deep learning", "neural networks", "Deep Learning"], "Scikit-learn": ["scikit-learn", "sklearn", "Scikit-Learn"],
    "Kubernetes": ["Kubernetes", "K8s", "Kubernetes (EKS/GKE)", "kubernetes"], "Docker": ["Docker", "containerization (Docker)", "Docker"],
    "AWS": ["AWS", "Amazon Web Services", "AWS (EC2, S3)"], "GCP": ["GCP", "Google Cloud"], "Azure": ["Azure", "Microsoft Azure"],
    "Large Language Models": ["LLMs", "large language models", "LLM", "foundation models"], "Generative AI": ["Generative AI", "GenAI", "generative AI"],
    "RAG": ["RAG", "retrieval-augmented generation", "RAG pipelines"], "Vector Databases": ["vector databases", "Pinecone", "FAISS", "pgvector", "Weaviate", "vector stores"],
    "Embeddings": ["embeddings", "semantic search", "text embeddings"], "LLMOps": ["LLMOps", "LLM observability"],
    "AI Agents": ["AI agents", "agentic workflows", "LangGraph", "multi-agent systems"], "LLM Evaluation": ["LLM evaluation", "evals and guardrails", "LLM evals"],
    "LLM APIs": ["the OpenAI API", "LLM APIs", "Anthropic API"], "LLM Fine-tuning": ["fine-tuning LLMs", "LoRA/QLoRA", "PEFT"],
    "Model Context Protocol": ["Model Context Protocol", "MCP servers"], "Prompt Engineering": ["prompt engineering", "prompt design"],
    "Apache Spark": ["Spark", "PySpark", "Apache Spark"], "Apache Airflow": ["Airflow", "Apache Airflow"], "Apache Kafka": ["Kafka", "Apache Kafka"],
    "ETL/ELT": ["ETL", "ETL/ELT pipelines", "data pipelines"], "PostgreSQL": ["PostgreSQL", "Postgres"], "Node.js": ["Node.js", "NodeJS"],
    "React": ["React", "React.js", "ReactJS"], "Power BI": ["Power BI", "PowerBI", "Power BI (DAX)"], "Excel": ["Excel", "advanced Excel", "MS Excel"],
    "CI/CD": ["CI/CD", "CI/CD pipelines", "continuous integration"], "Statistics": ["statistics", "statistical modeling", "statistical analysis"],
    "Data Visualization": ["data visualization", "dashboards"], "Data Analysis": ["data analysis", "exploratory data analysis", "data analytics"],
    "Communication": ["communication skills", "written and verbal communication"], "Collaboration": ["cross-functional collaboration", "teamwork"],
    "Problem Solving": ["problem-solving", "problem solving"], "Gradient Boosting": ["XGBoost", "LightGBM", "gradient boosting"],
    "MLOps": ["MLOps", "model deployment and monitoring", "ML pipelines"], "Terraform": ["Terraform", "infrastructure as code (Terraform)"],
    "Data Structures & Algorithms": ["data structures and algorithms", "data structures"], "Automated Testing": ["unit testing", "test automation", "TDD"],
    "Git": ["Git", "Git/GitHub", "version control (Git)"], "Agile & Scrum": ["Agile", "Scrum", "Agile/Scrum"], "Hadoop": ["Hadoop", "HDFS/MapReduce"],
    "Linux": ["Linux", "Linux/Unix"], "Bash": ["Bash", "shell scripting"], "Observability": ["Prometheus/Grafana", "observability", "Datadog"],
    "Lakehouse": ["Delta Lake", "lakehouse architecture", "Apache Iceberg"], "Data Modeling": ["data modeling", "dimensional modeling"],
    "Hugging Face": ["Hugging Face", "HuggingFace Transformers"], "Go": ["Go", "Golang"], "R": ["R", "R programming"],
    "Cybersecurity": ["information security", "cybersecurity"], "SIEM": ["SIEM", "Splunk"], "IAM": ["IAM", "identity and access management"],
    "Security Compliance": ["SOC 2", "ISO 27001", "GDPR"], "Stakeholder Management": ["stakeholder management", "working with business stakeholders"],
    "Business Intelligence": ["business intelligence", "BI reporting"], "Model Evaluation": ["model evaluation", "cross-validation"],
    "A/B Testing": ["A/B testing", "experimentation"], "Time Series Analysis": ["time series", "forecasting"], "NLP": ["NLP", "natural language processing"],
    "Computer Vision": ["computer vision", "OpenCV"], "Puppet/Chef": ["Puppet", "Chef"], "Informatica/SSIS": ["Informatica", "SSIS"],
    "Site Reliability Engineering": ["SRE practices", "site reliability engineering"], "Cloud Architecture": ["cloud architecture", "cloud-native design"],
}
for _k in list(ROLES):
    for _d in ("core", "optional"):
        ROLES[_k][_d] = {s: p for s, p in ROLES[_k][_d].items() if p > 0 and s not in ("Networking", "Attention")}

COMPANY_A = ["Northwind", "Bluepeak", "Quantica", "Heliotrope", "Nimbusly", "Arcadia", "Lumenor", "Cobaltix", "Ironbark",
             "Saffron", "Tidewater", "Kestrel", "Orchid", "Zephyra", "Granite", "Meridian", "Polaris", "Juniper", "Halcyon",
             "Copperleaf", "Silverline", "Brightwave", "Evergreen", "Crescent", "Atlasware"]
COMPANY_B = ["Analytics", "Labs", "Systems", "Health", "Financial", "Logistics", "Commerce", "Robotics", "Media", "Energy",
             "Bank", "Mobility", "Retail", "AI", "Cloud"]
INDUSTRY_BY_B = {"Analytics": "SaaS", "Labs": "SaaS", "Systems": "Enterprise Software", "Health": "Healthcare",
                 "Financial": "FinTech", "Logistics": "Logistics", "Commerce": "E-commerce", "Robotics": "Manufacturing",
                 "Media": "Media", "Energy": "Energy", "Bank": "Banking", "Mobility": "Automotive", "Retail": "E-commerce",
                 "AI": "AI Products", "Cloud": "Enterprise Software"}
LOCATIONS = [  # city, country, currency, share, salary multiplier vs US
    ("Bengaluru", "India", "INR", 0.15, 0.22), ("Hyderabad", "India", "INR", 0.08, 0.2), ("Pune", "India", "INR", 0.06, 0.19),
    ("Gurugram", "India", "INR", 0.05, 0.2), ("Mumbai", "India", "INR", 0.04, 0.21), ("New York", "United States", "USD", 0.09, 1.05),
    ("San Francisco", "United States", "USD", 0.08, 1.15), ("Seattle", "United States", "USD", 0.05, 1.08),
    ("Austin", "United States", "USD", 0.05, 0.95), ("London", "United Kingdom", "GBP", 0.08, 0.7),
    ("Berlin", "Germany", "EUR", 0.06, 0.66), ("Toronto", "Canada", "CAD", 0.05, 0.72), ("Singapore", "Singapore", "SGD", 0.05, 0.78),
    ("Remote", "United States", "USD", 0.11, 0.98),
]
TO_USD = {"USD": 1.0, "INR": 0.012, "GBP": 1.27, "EUR": 1.08, "CAD": 0.73, "SGD": 0.74}
SENIORITY = [("Entry", 0.2, (0, 2), 0.72), ("Mid", 0.4, (2, 5), 1.0), ("Senior", 0.3, (5, 8), 1.32), ("Lead", 0.1, (8, 12), 1.6)]
BASE_SALARY = {"Data Scientist": 128000, "Data Analyst": 86000, "ML Engineer": 150000, "AI Engineer": 160000,
               "Data Engineer": 138000, "Software Engineer": 135000, "DevOps Engineer": 130000, "Cloud Engineer": 132000,
               "Security Engineer": 138000, "BI Developer": 98000}
PREMIUM = {"Kubernetes": 0.05, "RAG": 0.07, "LLMOps": 0.08, "AI Agents": 0.07, "Large Language Models": 0.06,
           "Apache Spark": 0.04, "Rust": 0.06, "Go": 0.04, "Terraform": 0.04, "PyTorch": 0.04, "Distributed Systems": 0.05,
           "Excel": -0.04, "jQuery": -0.03, "SAS": -0.02, "Databricks": 0.03, "MLOps": 0.05, "Zero Trust": 0.04}
SEASONAL = [1.12, 1.08, 1.1, 1.0, 0.98, 0.97, 0.86, 0.95, 1.08, 1.1, 1.0, 0.8]
TITLE_VARIANTS = {"Data Scientist": ["Data Scientist", "Data Scientist", "Applied Scientist", "Data Scientist - Product"],
                  "Data Analyst": ["Data Analyst", "Business Data Analyst", "Product Analyst", "Analytics Specialist"],
                  "ML Engineer": ["Machine Learning Engineer", "ML Engineer", "MLOps Engineer"],
                  "AI Engineer": ["AI Engineer", "GenAI Engineer", "LLM Engineer", "Applied AI Engineer"],
                  "Data Engineer": ["Data Engineer", "Analytics Engineer", "Big Data Engineer"],
                  "Software Engineer": ["Software Engineer", "Backend Engineer", "Full Stack Engineer", "Frontend Engineer"],
                  "DevOps Engineer": ["DevOps Engineer", "Platform Engineer", "Site Reliability Engineer"],
                  "Cloud Engineer": ["Cloud Engineer", "Cloud Infrastructure Engineer", "Solutions Architect"],
                  "Security Engineer": ["Security Engineer", "Cybersecurity Analyst", "Cloud Security Engineer"],
                  "BI Developer": ["BI Developer", "Power BI Developer", "Business Intelligence Engineer"]}
RESPONSIBILITIES = {
    "Data Scientist": ["Build and validate predictive models that drive product and business decisions",
                       "Design experiments and analyse results with stakeholders",
                       "Translate ambiguous business questions into analytical approaches",
                       "Present findings to senior management through clear narratives"],
    "Data Analyst": ["Build and maintain dashboards used by business teams", "Write queries to answer ad-hoc business questions",
                     "Identify trends and anomalies in key metrics", "Partner with stakeholders to define KPIs"],
    "ML Engineer": ["Productionise machine learning models and own their lifecycle", "Build training and inference pipelines",
                    "Monitor model performance and data drift", "Optimise model latency and cost"],
    "AI Engineer": ["Design, build and ship LLM-powered features", "Develop retrieval pipelines and evaluate answer quality",
                    "Integrate foundation models with internal tools and data", "Establish evaluation and guardrail practices"],
    "Data Engineer": ["Design and maintain scalable data pipelines", "Model data for analytics and reporting",
                      "Ensure data quality, reliability and lineage", "Optimise warehouse performance and cost"],
    "Software Engineer": ["Design, build and maintain scalable services", "Write clean, tested and maintainable code",
                          "Participate in code reviews and architecture discussions", "Collaborate with product and design"],
    "DevOps Engineer": ["Own CI/CD and deployment automation", "Manage cloud infrastructure as code",
                        "Improve reliability, observability and incident response", "Harden and scale container platforms"],
    "Cloud Engineer": ["Design secure, cost-efficient cloud environments", "Automate provisioning and governance",
                       "Migrate workloads to the cloud", "Advise teams on cloud architecture"],
    "Security Engineer": ["Monitor, detect and respond to security incidents", "Run vulnerability assessments",
                          "Define and enforce security controls", "Lead security reviews of new systems"],
    "BI Developer": ["Develop semantic models and enterprise reports", "Translate requirements into BI solutions",
                     "Optimise report performance and data refreshes", "Train business users on self-service BI"],
}
TEAMS = ["Data", "Platform", "Product", "Analytics", "Engineering", "Applied Science", "Infrastructure"]
# skills implied by generated responsibility lines and titles (kept in ground truth so
# extraction evaluation does not penalise correct extractions from those lines)
RESP_TAGS = {
    "Build and maintain dashboards used by business teams": ["Data Visualization"],
    "Partner with stakeholders to define KPIs": ["Stakeholder Management"],
    "Design experiments and analyse results with stakeholders": ["Stakeholder Management"],
    "Design and maintain scalable data pipelines": ["ETL/ELT"],
    "Ensure data quality, reliability and lineage": ["Data Quality"],
    "Own CI/CD and deployment automation": ["CI/CD"],
    "Manage cloud infrastructure as code": ["Terraform"],
    "Improve reliability, observability and incident response": ["Observability", "Incident Response"],
    "Advise teams on cloud architecture": ["Cloud Architecture"],
}
TITLE_TAGS = {"ML Engineer": ["Machine Learning"], "Machine Learning Engineer": ["Machine Learning"],
              "MLOps Engineer": ["MLOps"], "GenAI Engineer": ["Generative AI"], "LLM Engineer": ["Large Language Models"],
              "Power BI Developer": ["Power BI"], "Site Reliability Engineer": ["Site Reliability Engineering"],
              "Business Intelligence Engineer": ["Business Intelligence"], "Cybersecurity Analyst": ["Cybersecurity"],
              "Cloud Security Engineer": ["Cloud Security"], "Data Scientist - Product": []}
REQ_TEMPLATES = ["Strong proficiency in {a}.", "Hands-on experience with {a}.", "Solid understanding of {a}.",
                 "Proven experience using {a} in production.", "Expertise in {a} is required.", "Must have experience with {a}."]
PREF_TEMPLATES = ["Experience with {a} is a plus.", "Familiarity with {a}.", "Exposure to {a} would be great.",
                  "Bonus: {a}.", "Knowledge of {a} is preferred.", "Nice to have: {a}."]
EDU = ["Bachelor's degree in Computer Science, Engineering or a related field.",
       "Bachelor's or Master's degree in Computer Science, Statistics, Mathematics or a related field.",
       "Master's degree in Data Science, Statistics or related field preferred.",
       "PhD in Computer Science, Machine Learning or related field is a plus.",
       "B.Tech in Computer Science or Information Technology."]


def _join(items: list[str]) -> str:
    if len(items) == 1:
        return items[0]
    return ", ".join(items[:-1]) + " and " + items[-1]


def _surface(rng: random.Random, skill: str) -> str:
    return rng.choice(SURFACE.get(skill, [skill]))


def _chunks(rng: random.Random, items: list[str]) -> list[list[str]]:
    out, i = [], 0
    while i < len(items):
        n = rng.choice([1, 1, 2, 3])
        out.append(items[i:i + n]); i += n
    return out


def generate(n_base: int = 165, seed: int = 42) -> tuple[list[dict], dict]:
    rng = random.Random(seed)
    nprng = np.random.default_rng(seed)
    companies = []
    for a in COMPANY_A:
        for b in rng.sample(COMPANY_B, 5):
            companies.append({"name": f"{a} {b}", "industry": INDUSTRY_BY_B[b],
                              "size": rng.choice(["Startup", "Mid-size", "Enterprise"])})
    roles = list(ROLES)
    loc_w = [l[3] for l in LOCATIONS]
    postings, truth = [], {}
    pid = 0
    for mi in range(N_MONTHS):
        y, m = START.year + (START.month - 1 + mi) // 12, (START.month - 1 + mi) % 12 + 1
        t = mi / (N_MONTHS - 1)
        volume = int(n_base * (1 + 0.18 * t) * SEASONAL[m - 1] * nprng.normal(1, 0.04))
        rw = [ROLES[r]["w0"] + (ROLES[r]["w1"] - ROLES[r]["w0"]) * t for r in roles]
        days = 28 if m == 2 else (30 if m in (4, 6, 9, 11) else 31)
        for _ in range(volume):
            pid += 1
            role = rng.choices(roles, rw)[0]
            prof = ROLES[role]
            sen, _, yrs, sal_mult = rng.choices(SENIORITY, [s[1] for s in SENIORITY])[0]
            city, country, cur, _, loc_mult = rng.choices(LOCATIONS, loc_w)[0]
            comp = rng.choice(companies)
            skills: dict[str, str] = {}
            for s, p in prof["core"].items():
                if rng.random() < min(0.97, p * trend_multiplier(s, t)):
                    skills[s] = "required" if rng.random() < 0.88 else "preferred"
            for s, p in prof["optional"].items():
                if rng.random() < min(0.9, p * trend_multiplier(s, t)):
                    skills[s] = "preferred" if rng.random() < 0.55 else "required"
            for _pass in range(2):
                for s in list(skills):
                    for pre, p in IMPLIES.get(s, []):
                        if pre not in skills and rng.random() < p * min(1.0, trend_multiplier(pre, t) + 0.3):
                            skills[pre] = "required"
            if not skills:
                skills[next(iter(prof["core"]))] = "required"
            title = rng.choice(TITLE_VARIANTS[role])
            full_title = f"{sen} {title}" if sen in ("Senior", "Lead") else (f"Junior {title}" if sen == "Entry" and rng.random() < 0.5 else title)
            for tag in TITLE_TAGS.get(title, []):
                skills.setdefault(tag, "required")
            min_y = rng.randint(*yrs)
            req = [s for s, r in skills.items() if r == "required"]
            pref = [s for s, r in skills.items() if r == "preferred"]
            rng.shuffle(req); rng.shuffle(pref)
            soft_req = [s for s in req if s in ("Communication", "Collaboration", "Problem Solving", "Stakeholder Management",
                                                "Critical Thinking", "Business Acumen", "Leadership")]
            tech_req = [s for s in req if s not in soft_req]
            lines = []
            html = rng.random() < 0.4
            lines.append(f"{comp['name']} is hiring a {full_title} to join our {rng.choice(TEAMS)} team in {city}.")
            lines.append(rng.choice(["We are a fast-growing company building products used by millions.",
                                     f"We build products for the {comp['industry']} sector.",
                                     "Join a team that values ownership, curiosity and impact."]))
            lines.append("")
            lines.append(rng.choice(["Responsibilities:", "What you'll do:", "Key Responsibilities"]))
            for r in rng.sample(RESPONSIBILITIES[role], 3):
                lines.append(f"- {r}")
                for tag in RESP_TAGS.get(r, []):
                    skills.setdefault(tag, "required")
            if tech_req and rng.random() < 0.5:
                pick = tech_req[:2]
                lines.append(f"- Build solutions using {_join([_surface(rng, s) for s in pick])}")
                tech_req = tech_req[2:]
            lines.append("")
            lines.append(rng.choice(["Requirements:", "Qualifications:", "What we're looking for:", "Must have:"]))
            lines.append(f"- {min_y}+ years of relevant industry experience.")
            for ch in _chunks(rng, tech_req):
                lines.append("- " + rng.choice(REQ_TEMPLATES).format(a=_join([_surface(rng, s) for s in ch])))
            if soft_req:
                lines.append(f"- Excellent {_join([_surface(rng, s) for s in soft_req])}.")
            if rng.random() < 0.7:
                lines.append("- " + rng.choice(EDU))
            if pref:
                lines.append("")
                inline = rng.random() < 0.35
                if not inline:
                    lines.append(rng.choice(["Nice to have:", "Preferred Qualifications:", "Bonus points:", "Good to have:"]))
                    for ch in _chunks(rng, pref):
                        lines.append("- " + _join([_surface(rng, s) for s in ch]))
                else:
                    for ch in _chunks(rng, pref):
                        lines.append("- " + rng.choice(PREF_TEMPLATES).format(a=_join([_surface(rng, s) for s in ch])))
            lines.append("")
            lines.append(rng.choice(["Benefits: health insurance, flexible hours, learning budget.",
                                     "We offer competitive pay, remote-friendly culture and wellness programs.",
                                     "We are an equal opportunity employer."]))
            text = "\n".join(lines)
            if html:
                text = "<div>" + "".join(f"<p>{l}</p>" if not l.startswith("- ") else f"<li>{l[2:]}</li>" for l in lines if l) \
                    .replace("&", "&amp;") + "</div>"
            disclosed = rng.random() < (0.75 if country == "United States" else 0.45)
            sal = None
            if disclosed:
                prem = sum(PREMIUM.get(s, 0) for s in skills)
                usd = BASE_SALARY[role] * sal_mult * loc_mult * (1 + prem) * nprng.lognormal(0, 0.08) * (1 + 0.03 * t)
                local = usd / TO_USD[cur]
                rnd = 100000 if cur == "INR" else 1000
                lo, hi = round(local * 0.9 / rnd) * rnd, round(local * 1.1 / rnd) * rnd
                sal = (lo, hi, cur, round((lo + hi) / 2 * TO_USD[cur]))
            day = rng.randint(1, days)
            postings.append({
                "external_id": f"SYN-{pid:06d}", "title": full_title, "role": role, "company": comp["name"],
                "industry": comp["industry"], "company_size": comp["size"], "location": city, "country": country,
                "remote": city == "Remote" or rng.random() < 0.12, "experience_level": sen, "min_years": min_y,
                "salary_min": sal[0] if sal else None, "salary_max": sal[1] if sal else None,
                "salary_currency": sal[2] if sal else None, "salary_usd_annual": sal[3] if sal else None,
                "posted_date": date(y, m, day).isoformat(), "source": SOURCE, "source_url": None,
                "is_synthetic": True, "description": text,
            })
            truth[f"SYN-{pid:06d}"] = skills
    return postings, truth


def main() -> None:
    postings, truth = generate()
    (PROCESSED_DIR / "synthetic_postings.json").write_text(json.dumps(postings))
    (PROCESSED_DIR / "synthetic_ground_truth.json").write_text(json.dumps(truth))
    print(f"generated {len(postings)} SYNTHETIC postings -> {PROCESSED_DIR}")


if __name__ == "__main__":
    main()
