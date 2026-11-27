"""Generates data/jobs.json (sample corpus). Replace with a real jobs dataset/API later."""
import json, pathlib
J = [
 ("j01","Backend Engineer Intern","Finovo","Remote","python fastapi postgresql redis","Build REST APIs in Python with FastAPI, design PostgreSQL schemas and add Redis caching for a payments dashboard."),
 ("j02","LLM Engineer Intern","Textwise","Bengaluru","python llm prompt engineering tool use","Build LLM-powered agents that call tools, produce structured JSON outputs and keep conversation memory."),
 ("j03","Machine Learning Intern","VisionAI","Pune","python pytorch computer vision","Train and evaluate image classification models, run experiments and report metrics."),
 ("j04","Search Engineer","JobLoop","Remote","python elasticsearch embeddings ranking","Own semantic search over a large changing jobs index using embeddings, hybrid retrieval and learning to rank."),
 ("j05","Data Analyst Intern","RetailX","Delhi","sql excel tableau","Write SQL queries, build dashboards and present weekly sales insights to stakeholders."),
 ("j06","Frontend Developer Intern","PixelForge","Noida","react typescript css","Build responsive React interfaces with TypeScript and component libraries."),
 ("j07","AI Engineer Intern","Retrievo","Remote","python rag embeddings vector database","Ship RAG pipelines: chunking, embedding, vector search with pgvector and answer generation with citations."),
 ("j08","DevOps Intern","CloudNest","Hyderabad","docker kubernetes aws ci cd","Containerise services with Docker, maintain CI/CD pipelines and deploy to AWS."),
 ("j09","Recommendation Systems Engineer","StreamBox","Remote","python recommender personalisation ranking","Build personalised ranking and recommendation models using user behaviour and embeddings."),
 ("j10","QA Automation Intern","TestHub","Gurugram","selenium playwright postman api testing","Write automated UI and API tests with Playwright, Selenium and Postman."),
 ("j11","Python Backend Developer","DataBridge","Noida","python django sql rest api","Develop Django REST APIs, optimise SQL queries and write unit tests."),
 ("j12","NLP Research Intern","LangLab","Remote","python nlp transformers evaluation","Fine-tune transformer models, design evaluation sets and analyse errors."),
 ("j13","Agent Platform Engineer","Orchestra","Bengaluru","python langgraph agents tool calling evals","Build reliable multi-step LLM agents with tool calling, tracing and automated evals."),
 ("j14","Full Stack Intern","NextWave","Remote","nextjs react node postgresql","Build features across Next.js frontend and Node backend with PostgreSQL."),
 ("j15","Data Engineer Intern","PipeLine","Mumbai","python airflow sql spark","Build ETL pipelines with Airflow and Spark, model warehouse tables in SQL."),
 ("j16","Mobile Developer Intern","AppCraft","Pune","flutter dart firebase","Build cross-platform mobile apps with Flutter and Firebase."),
 ("j17","Applied Scientist Intern","MatchMaker","Remote","python embeddings ranking evaluation ndcg","Improve candidate to job matching with embedding models and offline ranking metrics such as nDCG."),
 ("j18","Site Reliability Intern","UpTimely","Remote","linux monitoring python docker","Monitor production services, write runbooks and automate reliability checks in Python."),
 ("j19","Prompt Engineer Intern","PromptCo","Remote","prompt engineering llm evaluation structured outputs","Design prompts and JSON schemas, build LLM evaluation sets and track output quality."),
 ("j20","Security Analyst Intern","SafeNet","Delhi","networking siem python","Triage alerts in a SIEM and write Python scripts to automate investigations."),
 ("j21","Backend Engineer (Python)","HireWise","Remote","python fastapi celery redis docker","Build async job pipelines with Celery and Redis, expose FastAPI services and ship with Docker."),
 ("j22","Data Scientist Intern","InsightIQ","Bengaluru","python pandas statistics ab testing","Analyse experiments, build features with Pandas and present A/B test results."),
 ("j23","Embedded Systems Intern","ChipWorks","Chennai","c embedded rtos","Write C firmware for microcontrollers and debug hardware interfaces."),
 ("j24","GenAI Application Developer","Spark AI","Remote","python openai anthropic api streaming","Integrate LLM APIs into products, handle streaming, retries and cost tracking."),
]
rows=[dict(id=i,title=t,company=c,location=l,skills=s.split(),description=d) for i,t,c,l,s,d in J]
pathlib.Path(__file__).with_name("jobs.json").write_text(json.dumps(rows,indent=1))
print(len(rows),"jobs")
