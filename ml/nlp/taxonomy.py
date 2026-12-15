"""Canonical skill taxonomy.

Every extracted mention is normalised to one canonical skill name defined here.
Aliases are matched case-insensitively unless prefixed with "!" (case-sensitive,
used for short, ambiguous tokens such as "R", "Go", "ML", "BI").

Fields
------
name      canonical display name
category  one of CATEGORIES
kind      language | framework | tool | platform | concept | soft
level     1 foundational, 2 core, 3 advanced (used to orient learning sequences)
aliases   surface forms seen in job descriptions and resumes
desc      one-line description

`onet` / `esco` hold the matching O*NET "Technology Skills" commodity title or
ESCO preferred label where one exists, so the taxonomy can be re-aligned when
those public datasets are loaded (see ml/datasets/loaders.py).
"""
from __future__ import annotations

from dataclasses import dataclass, field

CATEGORIES: dict[str, dict] = {
    "Programming Languages": {"domain": "Software Development", "color": "#8b5cf6"},
    "Software Development": {"domain": "Software Development", "color": "#3b82f6"},
    "Cloud Platforms": {"domain": "Cloud Computing", "color": "#0891b2"},
    "DevOps & Infrastructure": {"domain": "Cloud Computing", "color": "#0d9488"},
    "Databases": {"domain": "Data Engineering", "color": "#d97706"},
    "Data Engineering": {"domain": "Data Engineering", "color": "#d97706"},
    "Machine Learning": {"domain": "AI & Machine Learning", "color": "#db2777"},
    "Generative AI": {"domain": "AI & Machine Learning", "color": "#8b5cf6"},
    "Statistics & Math": {"domain": "AI & Machine Learning", "color": "#4d9a0f"},
    "Data Visualization & BI": {"domain": "Business Intelligence", "color": "#3b82f6"},
    "Cybersecurity": {"domain": "Cybersecurity", "color": "#e5484d"},
    "Soft Skills": {"domain": "Professional Skills", "color": "#94a3b8"},
}

DOMAINS = [
    "AI & Machine Learning",
    "Cloud Computing",
    "Data Engineering",
    "Cybersecurity",
    "Software Development",
    "Business Intelligence",
]


@dataclass(frozen=True)
class SkillDef:
    name: str
    category: str
    kind: str
    level: int
    aliases: tuple[str, ...]
    desc: str
    onet: str | None = None
    esco: str | None = None

    @property
    def domain(self) -> str:
        return CATEGORIES[self.category]["domain"]

    @property
    def slug(self) -> str:
        return slugify(self.name)


def slugify(name: str) -> str:
    s = name.lower().replace("+", "p").replace("#", "sharp").replace(".", "-").replace("/", "-")
    out = []
    for ch in s:
        out.append(ch if ch.isalnum() else "-")
    slug = "".join(out)
    while "--" in slug:
        slug = slug.replace("--", "-")
    return slug.strip("-")


def _s(name, category, kind, level, aliases, desc, onet=None, esco=None) -> SkillDef:
    al = tuple(a.strip() for a in aliases.split("|") if a.strip())
    return SkillDef(name, category, kind, level, al, desc, onet, esco)


PL, SD, CL, DO, DB, DE, ML, GA, ST, BI, CS, SS = (
    "Programming Languages", "Software Development", "Cloud Platforms", "DevOps & Infrastructure",
    "Databases", "Data Engineering", "Machine Learning", "Generative AI", "Statistics & Math",
    "Data Visualization & BI", "Cybersecurity", "Soft Skills",
)

SKILLS: list[SkillDef] = [
    # ---------------- Programming languages
    _s("Python", PL, "language", 1, "python|python3|python 3|python programming", "General-purpose language dominant in data science, ML and backend work.", "Python", "Python (computer programming)"),
    _s("SQL", PL, "language", 1, "sql|t-sql|tsql|transact-sql|pl/sql|ansi sql|sql queries|structured query language", "Declarative language for querying and transforming relational data.", "Structured query language SQL", "SQL"),
    _s("Java", PL, "language", 1, "java|java 8|java 11|java 17|core java", "Statically typed JVM language used for enterprise backends.", "Oracle Java", "Java (computer programming)"),
    _s("JavaScript", PL, "language", 1, "javascript|js|es6|ecmascript|vanilla js", "The language of the web, used on frontend and (via Node) backend.", "JavaScript", "JavaScript"),
    _s("TypeScript", PL, "language", 2, "typescript", "Typed superset of JavaScript for large codebases.", "TypeScript", "TypeScript"),
    _s("R", PL, "language", 2, "!R|r programming|r language|rstudio|tidyverse|ggplot2", "Statistical computing language popular in analytics and research.", "R", "R"),
    _s("Scala", PL, "language", 2, "scala", "JVM language combining functional and OO styles; common with Spark.", "Scala", "Scala"),
    _s("Go", PL, "language", 2, "golang|!Go", "Compiled language built for concurrent network services.", "Go", "Go"),
    _s("Rust", PL, "language", 3, "rust|rustlang", "Memory-safe systems language with zero-cost abstractions.", "Rust", None),
    _s("C++", PL, "language", 2, "c++|cpp|modern c++", "High-performance systems language.", "C++", "C++"),
    _s("C#", PL, "language", 2, "c#|csharp|c sharp", "Microsoft's general-purpose language for the .NET platform.", "Microsoft Visual C#", "C#"),
    _s("Kotlin", PL, "language", 2, "kotlin", "Modern JVM language, default for Android.", "Kotlin", "Kotlin"),
    _s("Swift", PL, "language", 2, "swift|swiftui", "Apple's language for iOS and macOS apps.", "Apple Swift", "Swift (computer programming)"),
    _s("Bash", PL, "language", 1, "bash|shell scripting|shell scripts|shell script|bash scripting|unix shell", "Shell scripting for automation on Unix systems.", "Bash", None),
    _s("PHP", PL, "language", 1, "php|laravel", "Server-side scripting language for web applications.", "PHP: Hypertext Preprocessor", "PHP"),
    _s("Ruby", PL, "language", 2, "ruby|ruby on rails|rails", "Dynamic language known for the Rails web framework.", "Ruby", "Ruby (computer programming)"),
    _s("Perl", PL, "language", 2, "perl", "Text-processing scripting language, now largely legacy.", "Perl", "Perl"),
    _s("MATLAB", PL, "language", 2, "matlab|simulink|mathworks matlab", "Numerical computing environment used in engineering.", "The MathWorks MATLAB", "MATLAB"),
    # ---------------- Software development
    _s("React", SD, "framework", 2, "react|react.js|reactjs|react js|react hooks", "Component-based UI library for building web interfaces.", "React", None),
    _s("Angular", SD, "framework", 2, "angular|angular 2+|angular 14|angular 15", "TypeScript framework for single-page applications.", None, None),
    _s("AngularJS", SD, "framework", 2, "angularjs|angular.js|angular 1.x", "The original (now end-of-life) Angular 1.x framework.", None, None),
    _s("Vue.js", SD, "framework", 2, "vue|vue.js|vuejs|vue 3|nuxt", "Progressive JavaScript UI framework.", None, None),
    _s("Next.js", SD, "framework", 3, "next.js|nextjs|next js", "React meta-framework with server rendering and routing.", None, None),
    _s("Node.js", SD, "framework", 2, "node.js|nodejs|node js|node", "JavaScript runtime for server-side applications.", "Node.js", None),
    _s("Express.js", SD, "framework", 2, "express.js|expressjs|express js", "Minimal web framework for Node.js.", None, None),
    _s("Django", SD, "framework", 2, "django|django rest framework|drf", "Batteries-included Python web framework.", "Django", None),
    _s("Flask", SD, "framework", 2, "flask", "Lightweight Python web framework.", "Flask", None),
    _s("FastAPI", SD, "framework", 2, "fastapi|fast api", "Modern async Python framework for typed APIs.", None, None),
    _s("Spring Boot", SD, "framework", 2, "spring boot|springboot|spring framework|spring mvc", "Opinionated Java framework for production services.", "Spring Framework", None),
    _s(".NET", SD, "framework", 2, ".net|dotnet|asp.net|.net core|asp.net core|.net framework", "Microsoft's application platform.", "Microsoft .NET Framework", None),
    _s("jQuery", SD, "framework", 1, "jquery", "Legacy JavaScript DOM-manipulation library.", "jQuery", None),
    _s("HTML/CSS", SD, "language", 1, "html|css|html5|css3|html/css|scss|sass|hypertext markup language|cascading style sheets", "Markup and styling languages of the web.", "Hypertext markup language HTML", None),
    _s("Tailwind CSS", SD, "framework", 2, "tailwind|tailwind css|tailwindcss", "Utility-first CSS framework.", None, None),
    _s("Redux", SD, "framework", 2, "redux|redux toolkit", "Predictable state container for JavaScript apps.", None, None),
    _s("GraphQL", SD, "tool", 2, "graphql|apollo graphql", "Query language and runtime for APIs.", None, None),
    _s("REST APIs", SD, "concept", 1, "rest api|rest apis|restful|restful api|restful apis|restful services|api design", "Designing and consuming HTTP resource-oriented APIs.", None, "RESTful API"),
    _s("gRPC", SD, "tool", 3, "grpc|protobuf|protocol buffers", "High-performance RPC framework over HTTP/2.", None, None),
    _s("Microservices", SD, "concept", 3, "microservices|microservice architecture|micro-services|service-oriented architecture", "Architecture of small, independently deployable services.", None, None),
    _s("System Design", SD, "concept", 3, "system design|scalable systems|high-level design|low-level design|software architecture", "Designing scalable, reliable software systems.", None, None),
    _s("Distributed Systems", SD, "concept", 3, "distributed systems|distributed computing", "Systems whose components run across networked machines.", None, None),
    _s("Data Structures & Algorithms", SD, "concept", 1, "data structures|algorithms|dsa|data structures and algorithms", "Core computer-science foundations for efficient code.", None, None),
    _s("Automated Testing", SD, "concept", 2, "unit testing|automated testing|test automation|tdd|test-driven development|pytest|jest|junit|selenium|integration testing", "Writing automated tests that keep code correct.", None, None),
    _s("Git", SD, "tool", 1, "git|github|gitlab|bitbucket|atlassian bitbucket|version control", "Distributed version control.", "Git", "Git"),
    _s("SVN", SD, "tool", 1, "svn|subversion|tortoisesvn", "Centralised version control system (legacy).", "Apache Subversion SVN", None),
    _s("Agile & Scrum", SD, "concept", 1, "agile|scrum|kanban|jira|atlassian jira|sprint planning|agile methodologies", "Iterative delivery practices and their tooling.", "Atlassian JIRA", None),
    _s("Mobile Development", SD, "concept", 2, "android development|ios development|react native|flutter|mobile development|google android|apple ios", "Building native or cross-platform mobile apps.", None, None),
    # ---------------- Cloud
    _s("AWS", CL, "platform", 2, "aws|amazon web services|ec2|amazon s3|aws s3|cloudformation", "Amazon's cloud platform.", "Amazon Web Services AWS software", None),
    _s("Azure", CL, "platform", 2, "azure|microsoft azure|azure devops|azure data factory", "Microsoft's cloud platform.", "Microsoft Azure software", None),
    _s("GCP", CL, "platform", 2, "gcp|google cloud|google cloud platform", "Google's cloud platform.", "Google Cloud software", None),
    _s("Serverless", CL, "concept", 3, "serverless|aws lambda|lambda functions|azure functions|cloud functions|cloud run", "Running code without managing servers.", None, None),
    _s("Amazon SageMaker", CL, "platform", 3, "sagemaker|amazon sagemaker|aws sagemaker", "AWS managed ML platform.", None, None),
    _s("Vertex AI", CL, "platform", 3, "vertex ai|google vertex", "Google Cloud managed ML and GenAI platform.", None, None),
    _s("Azure OpenAI", CL, "platform", 3, "azure openai|azure ai studio|azure ai foundry", "Microsoft-hosted access to large language models.", None, None),
    _s("Cloud Architecture", CL, "concept", 3, "cloud architecture|cloud-native|cloud native|multi-cloud|hybrid cloud", "Designing systems for cloud environments.", None, None),
    # ---------------- DevOps
    _s("Docker", DO, "tool", 2, "docker|containerization|containerisation|docker compose|dockerfile", "Packages applications into portable containers.", "Docker", "Docker"),
    _s("Kubernetes", DO, "platform", 3, "kubernetes|k8s|eks|aks|gke|openshift|red hat openshift", "Container orchestration platform.", "Kubernetes", "Kubernetes"),
    _s("Terraform", DO, "tool", 3, "terraform|infrastructure as code|iac|pulumi", "Declarative infrastructure-as-code tool.", "HashiCorp Terraform", None),
    _s("Ansible", DO, "tool", 2, "ansible", "Agentless configuration management.", "Red Hat Ansible", None),
    _s("Puppet/Chef", DO, "tool", 2, "puppet|chef|saltstack", "Legacy agent-based configuration management.", "Puppet", None),
    _s("Jenkins", DO, "tool", 2, "jenkins|jenkins pipelines", "Self-hosted CI automation server.", "Jenkins CI", None),
    _s("GitHub Actions", DO, "tool", 2, "github actions|gitlab ci|gitlab ci/cd", "Workflow automation built into code hosts.", None, None),
    _s("CI/CD", DO, "concept", 2, "ci/cd|cicd|ci cd|continuous integration|continuous delivery|continuous deployment|ci/cd pipelines", "Automated build, test and release pipelines.", None, None),
    _s("Linux", DO, "platform", 1, "linux|unix|ubuntu|rhel|red hat enterprise linux|centos", "Unix-like operating system powering servers.", "Linux", "Linux"),
    _s("Helm", DO, "tool", 3, "helm|helm charts", "Package manager for Kubernetes.", None, None),
    _s("Observability", DO, "concept", 3, "observability|prometheus|grafana|grafana labs|datadog|opentelemetry|new relic|monitoring and alerting", "Metrics, logs and traces to understand running systems.", None, None),
    _s("GitOps", DO, "concept", 3, "gitops|argocd|argo cd|flux cd", "Declarative deployments driven from Git.", None, None),
    _s("Site Reliability Engineering", DO, "concept", 3, "sre|site reliability|site reliability engineering|slos|incident management", "Engineering discipline for reliable production systems.", None, None),
    # ---------------- Databases
    _s("PostgreSQL", DB, "tool", 2, "postgresql|postgres|psql", "Advanced open-source relational database.", "PostgreSQL", "PostgreSQL"),
    _s("MySQL", DB, "tool", 1, "mysql|mariadb", "Popular open-source relational database.", "MySQL", "MySQL"),
    _s("MongoDB", DB, "tool", 2, "mongodb|mongo|mongoose", "Document-oriented NoSQL database.", "MongoDB", "MongoDB"),
    _s("Redis", DB, "tool", 2, "redis|memcached", "In-memory key-value store and cache.", "Redis", None),
    _s("Cassandra", DB, "tool", 3, "cassandra|scylladb", "Wide-column distributed database.", "Apache Cassandra", None),
    _s("Elasticsearch", DB, "tool", 3, "elasticsearch|elastic search|elk stack|elk|opensearch|kibana", "Distributed search and analytics engine.", "Elasticsearch", None),
    _s("Oracle Database", DB, "tool", 2, "oracle database|oracle db|oracle sql|oracle 19c|oracle", "Commercial enterprise relational database.", "Oracle Database", None),
    _s("SQL Server", DB, "tool", 2, "sql server|mssql|ms sql|microsoft sql server", "Microsoft's relational database.", "Microsoft SQL Server", None),
    _s("NoSQL", DB, "concept", 2, "nosql|non-relational databases", "Non-relational data stores.", None, "NoSQL"),
    _s("Snowflake", DB, "platform", 2, "snowflake|snowpark", "Cloud data warehouse.", None, None),
    _s("BigQuery", DB, "platform", 2, "bigquery|big query", "Google's serverless data warehouse.", None, None),
    _s("Redshift", DB, "platform", 2, "redshift|amazon redshift", "AWS data warehouse.", None, None),
    _s("DynamoDB", DB, "tool", 3, "dynamodb|dynamo db", "AWS managed key-value database.", None, None),
    _s("Data Warehousing", DB, "concept", 2, "data warehousing|data warehouse|data warehouses|dwh|data marts", "Designing analytical stores for reporting.", None, "data warehouse"),
    _s("Data Modeling", DB, "concept", 2, "data modeling|data modelling|dimensional modeling|dimensional modelling|star schema|kimball", "Structuring data for analytics and applications.", None, None),
    # ---------------- Data engineering
    _s("Apache Spark", DE, "framework", 3, "spark|apache spark|pyspark|spark sql|spark streaming", "Distributed engine for large-scale data processing.", "Apache Spark", None),
    _s("Hadoop", DE, "platform", 3, "hadoop|hdfs|mapreduce|map reduce|cloudera", "Legacy distributed storage/processing ecosystem.", "Apache Hadoop", "Hadoop"),
    _s("Hive", DE, "tool", 3, "hive|hiveql|apache hive", "SQL-on-Hadoop data warehouse.", "Apache Hive", None),
    _s("Apache Pig", DE, "tool", 3, "apache pig|pig latin", "Legacy Hadoop scripting platform.", "Apache Pig", None),
    _s("Apache Kafka", DE, "platform", 3, "kafka|apache kafka|kafka streams|confluent", "Distributed event-streaming platform.", "Apache Kafka", None),
    _s("Apache Airflow", DE, "tool", 3, "airflow|apache airflow|dagster|prefect", "Workflow orchestration for data pipelines.", None, None),
    _s("dbt", DE, "tool", 2, "dbt|data build tool|dbt core|dbt cloud", "SQL-first transformation framework for the warehouse.", None, None),
    _s("ETL/ELT", DE, "concept", 2, "etl|elt|etl pipelines|elt pipelines|data pipelines|data pipeline|data ingestion", "Extracting, transforming and loading data.", None, "ETL"),
    _s("Databricks", DE, "platform", 3, "databricks|unity catalog", "Unified analytics platform built on Spark.", None, None),
    _s("Apache Flink", DE, "framework", 3, "flink|apache flink", "Stateful stream-processing engine.", None, None),
    _s("Lakehouse", DE, "concept", 3, "lakehouse|data lakehouse|delta lake|apache iceberg|iceberg|data lake|data lakes", "Open table formats combining lake and warehouse.", None, None),
    _s("Stream Processing", DE, "concept", 3, "stream processing|real-time data|real-time streaming|event streaming|streaming pipelines", "Processing data continuously as it arrives.", None, None),
    _s("Data Quality", DE, "concept", 2, "data quality|great expectations|data validation|data observability", "Testing and monitoring data correctness.", None, None),
    _s("Data Governance", DE, "concept", 3, "data governance|data catalog|data lineage|master data management|mdm", "Policies and tooling for trusted, compliant data.", None, None),
    _s("Informatica/SSIS", DE, "tool", 2, "informatica|ssis|sql server integration services|talend|datastage", "Legacy GUI-based ETL suites.", "Informatica", None),
    # ---------------- Machine learning
    _s("Machine Learning", ML, "concept", 2, "machine learning|!ML|ml models|ml algorithms|supervised learning|unsupervised learning", "Algorithms that learn patterns from data.", None, "machine learning"),
    _s("Deep Learning", ML, "concept", 3, "deep learning|neural networks|neural network|cnn|cnns|rnn|lstm|transformer models", "Multi-layer neural network methods.", None, "deep learning"),
    _s("Scikit-learn", ML, "framework", 2, "scikit-learn|sklearn|scikit learn|scikitlearn", "Python's standard classical-ML library.", "scikit-learn", None),
    _s("TensorFlow", ML, "framework", 3, "tensorflow|tensorflow 2|tf.keras", "Google's deep-learning framework.", "TensorFlow", None),
    _s("Keras", ML, "framework", 3, "keras", "High-level neural-network API.", None, None),
    _s("PyTorch", ML, "framework", 3, "pytorch|torch|pytorch lightning", "Dynamic deep-learning framework dominant in research and GenAI.", "PyTorch", None),
    _s("Gradient Boosting", ML, "framework", 2, "xgboost|lightgbm|catboost|gradient boosting|gbm|gradient boosted trees", "Tree-ensemble methods (XGBoost, LightGBM, CatBoost).", None, None),
    _s("Pandas", ML, "framework", 2, "pandas|pandas dataframes", "Python library for tabular data manipulation.", "pandas", None),
    _s("NumPy", ML, "framework", 2, "numpy|num py", "Python library for n-dimensional arrays and numerics.", "NumPy", None),
    _s("NLP", ML, "concept", 3, "nlp|natural language processing|text mining|text analytics|named entity recognition", "Computational analysis of human language.", None, "natural language processing"),
    _s("Computer Vision", ML, "concept", 3, "computer vision|image processing|opencv|object detection|image classification", "Extracting information from images and video.", None, "computer vision"),
    _s("MLOps", ML, "concept", 3, "mlops|ml ops|model deployment|model monitoring|ml pipelines|model serving|ml platform", "Practices for deploying and operating ML in production.", None, None),
    _s("MLflow", ML, "tool", 3, "mlflow|weights & biases|wandb|experiment tracking", "Experiment tracking and model registry tooling.", None, None),
    _s("Feature Engineering", ML, "concept", 2, "feature engineering|feature selection|feature store|feature stores", "Crafting model inputs from raw data.", None, None),
    _s("Model Evaluation", ML, "concept", 2, "model evaluation|cross-validation|cross validation|model validation|evaluation metrics|precision and recall", "Measuring model quality honestly.", None, None),
    _s("Recommender Systems", ML, "concept", 3, "recommender systems|recommendation systems|recommendation engines|collaborative filtering", "Models that rank items for users.", None, None),
    _s("Time Series Analysis", ML, "concept", 2, "time series|time-series|forecasting|arima|prophet|demand forecasting", "Modelling and forecasting sequential data.", None, None),
    _s("Reinforcement Learning", ML, "concept", 3, "reinforcement learning|deep reinforcement learning", "Learning policies from reward signals.", None, None),
    _s("Hugging Face", ML, "framework", 3, "hugging face|huggingface|transformers library|hf transformers", "Hub and libraries for pretrained transformer models.", None, None),
    _s("spaCy", ML, "framework", 3, "spacy|nltk", "Industrial NLP libraries.", None, None),
    _s("Jupyter", ML, "tool", 1, "jupyter|jupyter notebooks|jupyterlab|notebooks", "Interactive computing notebooks.", "Project Jupyter", None),
    _s("Kubeflow", ML, "platform", 3, "kubeflow", "ML workflows on Kubernetes.", None, None),
    # ---------------- Generative AI
    _s("Generative AI", GA, "concept", 3, "generative ai|genai|gen ai|gen-ai|generative models", "Models that generate text, images or code.", None, None),
    _s("Large Language Models", GA, "concept", 3, "llm|llms|large language models|large language model|foundation models|gpt models", "Transformer models trained on large text corpora.", None, None),
    _s("Prompt Engineering", GA, "concept", 3, "prompt engineering|prompt design|prompting techniques|few-shot prompting|chain-of-thought", "Designing inputs that steer LLM behaviour.", None, None),
    _s("RAG", GA, "concept", 3, "rag|retrieval-augmented generation|retrieval augmented generation|rag pipelines|rag systems", "Grounding LLM outputs in retrieved documents.", None, None),
    _s("LangChain", GA, "framework", 3, "langchain|lang chain", "Framework for composing LLM applications.", None, None),
    _s("LlamaIndex", GA, "framework", 3, "llamaindex|llama index|llama-index", "Data framework for LLM retrieval apps.", None, None),
    _s("Vector Databases", GA, "tool", 3, "vector database|vector databases|vector db|vector store|vector stores|pinecone|weaviate|milvus|faiss|chromadb|qdrant|pgvector", "Stores for similarity search over embeddings.", None, None),
    _s("Embeddings", GA, "concept", 3, "embeddings|sentence transformers|semantic search|text embeddings|vector search", "Dense vector representations for semantic similarity.", None, None),
    _s("LLMOps", GA, "concept", 3, "llmops|llm ops|llm observability|llm deployment|llm monitoring", "Operating LLM applications in production.", None, None),
    _s("LLM Fine-tuning", GA, "concept", 3, "fine-tuning llms|llm fine-tuning|fine-tune llms|lora|qlora|peft|rlhf|instruction tuning", "Adapting foundation models to tasks and domains.", None, None),
    _s("AI Agents", GA, "concept", 3, "ai agents|agentic ai|agentic workflows|agentic systems|multi-agent systems|autonomous agents|langgraph|crewai", "LLM systems that plan and call tools autonomously.", None, None),
    _s("LLM Evaluation", GA, "concept", 3, "llm evaluation|llm evals|ai evaluation|evals|guardrails|llm-as-a-judge|red teaming", "Measuring quality and safety of LLM outputs.", None, None),
    _s("LLM APIs", GA, "tool", 2, "openai api|openai|openai chatgpt|chatgpt|anthropic api|claude api|gemini api|llm apis|gpt-4|gpt-4o", "Hosted model APIs for building AI features.", None, None),
    _s("Model Context Protocol", GA, "tool", 3, "model context protocol|mcp servers|!MCP", "Open protocol connecting LLM apps to tools and data.", None, None),
    _s("Diffusion Models", GA, "concept", 3, "diffusion models|stable diffusion|text-to-image", "Generative models for images and media.", None, None),
    # ---------------- Statistics & math
    _s("Statistics", ST, "concept", 1, "statistics|statistical analysis|statistical modeling|statistical modelling|inferential statistics|descriptive statistics|regression analysis", "Collecting, summarising and inferring from data.", None, "statistics"),
    _s("Probability", ST, "concept", 1, "probability|probability theory", "Mathematics of uncertainty.", None, None),
    _s("Linear Algebra", ST, "concept", 2, "linear algebra|matrix algebra", "Vectors and matrices underlying ML.", None, None),
    _s("A/B Testing", ST, "concept", 2, "a/b testing|ab testing|a/b tests|experimentation|hypothesis testing|causal inference", "Designing and analysing controlled experiments.", None, None),
    _s("Bayesian Methods", ST, "concept", 3, "bayesian|bayesian statistics|bayesian inference|pymc", "Probabilistic modelling with priors.", None, None),
    # ---------------- Data viz & BI
    _s("Power BI", BI, "tool", 2, "power bi|powerbi|dax|power query", "Microsoft's BI and dashboarding suite.", "Microsoft Power BI", None),
    _s("Tableau", BI, "tool", 2, "tableau|tableau desktop|tableau server", "Visual analytics and dashboarding platform.", "Tableau", None),
    _s("Excel", BI, "tool", 1, "!Excel|ms excel|microsoft excel|advanced excel|vlookup|pivot tables|spreadsheets", "Spreadsheet analysis and modelling.", "Microsoft Excel", "Microsoft Excel"),
    _s("Looker", BI, "tool", 2, "looker|lookml|looker studio|looker analytics|google data studio", "Google's BI and semantic-layer platform.", None, None),
    _s("Qlik", BI, "tool", 2, "qlik|qlikview|qlik sense", "BI platform with associative engine.", None, None),
    _s("Data Visualization", BI, "concept", 1, "data visualization|data visualisation|dashboards|dashboarding|visualizations", "Communicating data through charts and dashboards.", None, "data visualisation"),
    _s("Matplotlib", BI, "framework", 2, "matplotlib|seaborn", "Python plotting libraries.", None, None),
    _s("Plotly", BI, "framework", 2, "plotly|dash|streamlit", "Interactive Python charting and data apps.", None, None),
    _s("D3.js", BI, "framework", 3, "d3|d3.js|d3js", "Low-level JavaScript visualisation library.", None, None),
    _s("Business Intelligence", BI, "concept", 2, "business intelligence|!BI|bi reporting|bi tools", "Turning data into decisions via reporting.", None, "business intelligence"),
    _s("Data Analysis", BI, "concept", 1, "data analysis|data analytics|exploratory data analysis|eda|analytical skills", "Inspecting and interpreting data to answer questions.", None, "data analysis"),
    _s("SAS", BI, "tool", 2, "sas|sas programming|sas enterprise", "Commercial statistical software suite (legacy in many orgs).", "SAS", None),
    _s("SPSS", BI, "tool", 2, "spss|ibm spss", "IBM statistical package (legacy).", "IBM SPSS Statistics", None),
    _s("Google Analytics", BI, "tool", 1, "google analytics|ga4", "Web analytics platform.", None, None),
    _s("Data Storytelling", BI, "concept", 2, "data storytelling|storytelling with data|data-driven storytelling", "Turning analysis into narratives stakeholders act on.", None, None),
    # ---------------- Cybersecurity
    _s("Cybersecurity", CS, "concept", 2, "cybersecurity|cyber security|information security|infosec|security engineering", "Protecting systems and data from attack.", None, None),
    _s("Network Security", CS, "concept", 2, "network security|firewalls|vpn|ids/ips|tcp/ip", "Securing network infrastructure and traffic.", None, None),
    _s("SIEM", CS, "tool", 3, "siem|splunk|splunk enterprise|microsoft sentinel|qradar", "Security information and event management.", None, None),
    _s("Penetration Testing", CS, "concept", 3, "penetration testing|pentesting|pen testing|ethical hacking|burp suite", "Simulated attacks to find vulnerabilities.", None, None),
    _s("Cloud Security", CS, "concept", 3, "cloud security|cspm|aws security|cloud security posture", "Securing cloud workloads and configuration.", None, None),
    _s("IAM", CS, "concept", 2, "iam|identity and access management|okta|sso|oauth|active directory", "Managing identities and permissions.", None, None),
    _s("Zero Trust", CS, "concept", 3, "zero trust|zero-trust|ztna", "Security model that verifies every request.", None, None),
    _s("Vulnerability Management", CS, "concept", 2, "vulnerability management|vulnerability assessment|vulnerability scanning|nessus|qualys", "Finding and remediating weaknesses.", None, None),
    _s("DevSecOps", CS, "concept", 3, "devsecops|shift-left security|sast|dast|container security", "Embedding security into delivery pipelines.", None, None),
    _s("Threat Modeling", CS, "concept", 3, "threat modeling|threat modelling|threat intelligence|mitre att&ck", "Analysing how systems could be attacked.", None, None),
    _s("Security Compliance", CS, "concept", 2, "soc 2|iso 27001|gdpr|hipaa|pci dss|nist", "Regulatory and framework compliance.", None, None),
    _s("Incident Response", CS, "concept", 2, "incident response|digital forensics|security operations|soc analyst", "Detecting, containing and recovering from incidents.", None, None),
    # ---------------- Soft skills
    _s("Communication", SS, "soft", 1, "communication skills|communication|written and verbal|verbal and written|presentation skills", "Explaining ideas clearly to technical and non-technical audiences.", None, "communication"),
    _s("Problem Solving", SS, "soft", 1, "problem solving|problem-solving|analytical thinking|troubleshooting", "Breaking down ambiguous problems and resolving them.", None, "solve problems"),
    _s("Collaboration", SS, "soft", 1, "collaboration|teamwork|team player|cross-functional|cross functional", "Working effectively with others across functions.", None, "work in teams"),
    _s("Leadership", SS, "soft", 2, "leadership|mentoring|mentor junior|people management|technical leadership", "Guiding people and technical direction.", None, "leadership principles"),
    _s("Stakeholder Management", SS, "soft", 2, "stakeholder management|stakeholders|client-facing|business stakeholders", "Aligning and managing expectations of stakeholders.", None, None),
    _s("Critical Thinking", SS, "soft", 1, "critical thinking|attention to detail|intellectual curiosity", "Evaluating evidence and reasoning carefully.", None, "think critically"),
    _s("Project Management", SS, "soft", 2, "project management|pmp|roadmap planning|prioritization", "Planning and delivering work on time.", None, "project management"),
    _s("Business Acumen", SS, "soft", 2, "business acumen|domain knowledge|product sense|business understanding", "Understanding how work creates business value.", None, None),
]

SKILL_BY_NAME: dict[str, SkillDef] = {s.name: s for s in SKILLS}
assert len(SKILL_BY_NAME) == len(SKILLS), "duplicate canonical skill names"

# Canonical synonyms for normalising free-text skill lists (e.g. resume "Skills:" lines).
def alias_table() -> dict[str, str]:
    table: dict[str, str] = {}
    for s in SKILLS:
        table[s.name.lower()] = s.name
        for a in s.aliases:
            key = a[1:].lower() if a.startswith("!") else a.lower()
            table.setdefault(key, s.name)
    return table
