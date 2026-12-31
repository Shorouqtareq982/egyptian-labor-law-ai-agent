# 🚀 [Tips Hindawi](https://www.tipshindawi.com/) Challenge (December) 2026 
🔗 **Live demo:** https://egyptian-labor-law-ai-agent-7gsminepawivjrf9a3638w.streamlit.app/

> 🏆 This repository is my official submission for the [ **Tips Hindawi** ](https://www.tipshindawi.com/) **Challenge (December) 2026**.

## 👤 Participant

| Field            | Value                                |
| ---------------- | ------------------------------------ |
| Full Name        | Shorouq Tareq Ahmed Abouelnaga       |
| Project Name     | Egyptian Labor Law Reasoning System  |
| GitHub Username  | Shorouqtareq982                      |
| Challenge Batch  | December 2026                       |
| Training Program | Large Language Models (LLMs) Program |
| Organization     | [**Edrak for Ai**](https://edrak4ai.com/en)                         |

---

# 📖 Project Overview

**Egyptian Labor Law Reasoning System** is an Arabic-first, multi-agent, RAG-based legal assistant built on Egyptian Labor Law No. 14 of 2025. A worker or an employer describes a problem in Egyptian Arabic, and the system analyzes the case, retrieves the related articles, builds a structured analysis for both sides, and checks its citations against the sources.

> ⚠️ This is an assistive tool, not legal advice.

---

# 🏗️ System Architecture

```mermaid
flowchart TB
    USER(["👤 User<br/>problem in Egyptian Arabic"]) --> UI["🖥️ Streamlit UI"]
    UI --> A

    subgraph GRAPH["🧠 LangGraph workflow"]
        direction TB
        A["1. Case Analyzer"]
        A -->|"out of scope"| O["Out-of-scope message"]
        A -->|"missing facts"| Q["Clarifying questions"]
        A -->|"ready"| R["2. Legal Researcher"]
        R --> S["3. Legal Reasoner"]
        S --> C["4. Critical Reviewer"]
        C -->|"failed: one retry"| S
        C -->|"passed, or retry used"| G["Report Builder"]
    end

    subgraph RET["🔎 Hybrid retrieval"]
        direction TB
        V[("FAISS<br/>semantic search")] --> F["Rank fusion<br/>+ neighbouring articles"]
        K["BM25<br/>keyword search"] --> F
    end

    subgraph OFF["📚 Offline indexing"]
        direction LR
        PDF["Law 14 / 2025 PDF"] --> L["PyMuPDF loader"] --> CL["Arabic cleaning"] --> SP["Article-aware split"] --> E["E5 embeddings"]
    end

    E --> V
    SP -.->|"same chunks"| K
    R <-->|"queries / articles"| F
    A & R & S & C <-.-> LLM["☁️ Groq LLMs"]
    G --> OUT(["📄 Report: articles with their text,<br/>both sides, analysis, limitations"])

    classDef agent fill:#1f4e79,stroke:#0b2a45,color:#ffffff
    classDef store fill:#e8f1fb,stroke:#1f4e79,color:#0b2a45
    classDef ext fill:#fff1d6,stroke:#b7791f,color:#4a2f00
    class A,R,S,C agent
    class V,K,F,PDF,L,CL,SP,E store
    class LLM ext
```

| Agent | Role | Default model (Groq) |
| ----- | ---- | -------------------- |
| Case Analyzer | Classifies the case and detects missing facts | `openai/gpt-oss-20b` |
| Legal Researcher | Turns colloquial Arabic into formal search queries | `openai/gpt-oss-20b` |
| Legal Reasoner | Builds the analysis for both sides | `openai/gpt-oss-120b` |
| Critical Reviewer | Reviews the reasoning and citations | `qwen/qwen3.8-27b` |

Embeddings (`intfloat/multilingual-e5-small`) run locally; only the four LLM agents call Groq.

> ⚠️ This is an assistive tool, not legal advice.

---

# ✨ Features

* **Four specialized agents:** Case Analyzer, Legal Researcher, Legal Reasoner and Critical Reviewer, orchestrated with LangGraph.
* **Colloquial input:** the researcher rewrites Egyptian Arabic into formal legal search queries.
* **Hybrid, article-aware retrieval:** the law is split on article boundaries; semantic (FAISS) and keyword (BM25) results from several queries are merged with Reciprocal Rank Fusion, plus the neighbouring articles of the best hits.
* **Citation checking:** code verifies that every cited article was actually retrieved, then an LLM reviews the reasoning. A failed review triggers one retry.
* **Original article text:** the report takes article text and page numbers from the database, not from the model.
* **Clarifying questions:** the system asks for essential missing details before analyzing.
* **Structured report:** a fixed Pydantic schema, downloadable as PDF, with a formal analysis and a colloquial summary.

---

# 🛠️ Technologies Used

| Technology | Purpose |
| ---------- | ------- |
| Python | Implementation language |
| LangChain | Prompts, chains, retriever |
| LangGraph | Workflow, shared state, conditional routing |
| Groq API (`gpt-oss-20b`, `gpt-oss-120b`, `qwen3.8-27b`) | LLM inference |
| HuggingFace `intfloat/multilingual-e5-small` | Embeddings |
| FAISS | Vector similarity search |
| PyMuPDF | PDF text extraction |
| Pydantic | Structured output |
| Streamlit | User interface |
| pytest | Testing |

---

# ⚙️ Installation

Requirements: Windows with Python 3.11 or 3.12 (recommended) and a Groq API key.

```powershell
cd egyptian-labor-law-ai
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
copy .env.example .env      # then add your GROQ_API_KEY to .env
```

The law PDF is expected at `data\labor_law_2025.pdf`.

Build the vector database (once, or when the law is updated):

```powershell
.\.venv\Scripts\python -m ingestion.inspect_pdf     # check text and article extraction
.\.venv\Scripts\python -m ingestion.vector_store    # downloads the embedding model on first run
```

---

# 🚀 Usage

```powershell
.\.venv\Scripts\python -m streamlit run app.py
```

1. Describe the problem, for example: «الشركة فصلتني بدون إنذار بعد سنتين شغل».
2. Answer any follow-up questions.
3. Read the report: case classification, relevant articles, both parties' positions, legal analysis, missing information, and limitations.

Testing and evaluation:

```powershell
.\.venv\Scripts\python -m pytest -q                    # offline tests, no API key needed
.\.venv\Scripts\python -m tests.evaluate_retrieval --dataset tests/evaluation_cases.json
.\.venv\Scripts\python -m tests.evaluate_system              # end to end, needs a Groq key

# Evaluation tools (method, vector database, and holdout comparisons)
.\.venv\Scripts\python -m pip install -r evaluation-tools\requirements-eval.txt
.\.venv\Scripts\python -m evaluation-tools.tests.evaluate --dbs
.\.venv\Scripts\python -m evaluation-tools.tests.evaluate --cases tests\holdout_cases.json
```

---

## Deploying on Streamlit Cloud

Add the key in **Settings → Secrets** (never commit `.env`):

```toml
GROQ_API_KEY = "your_key"
```

The `data/faiss_index/` folder must be in the repository, built with the same embedding model the app uses.

---

# 📸 Demo

**1. The home screen and case entry**

![Case entry](images/1.jpeg)

**2. Colloquial Egyptian Arabic case and summary**

![Case summary](images/2.jpeg)

**3. Legal positions and supporting articles**

![Worker and employer positions](images/3.jpeg)

**4. Detailed sources and PDF download**

![Legal sources and PDF download](images/4.jpeg)

---

# 📈 Results

* Extracted all **298 law articles** and **13 promulgation articles** from the Official Gazette PDF.
* Solved Arabic extraction problems (reversed digits, displaced letters) by rebuilding lines from glyph positions.
* Offline tests cover cleaning, splitting, extraction and the workflow routes, without calling Groq.

**Retrieval evaluation** (50 development questions, top 10):

| Method | Recall@10 | Precision@10 | MRR@10 | Hit@5 |
| ------ | --------- | ------------ | ------ | ----- |
| BM25 | 57.0% | 6.0% | 28.5% | 44.0% |
| BM25 + glossary | 84.0% | 9.0% | 55.1% | 72.0% |
| FAISS semantic | 65.0% | 6.8% | 36.2% | 56.0% |
| FAISS semantic + glossary | 84.0% | 9.0% | 52.9% | 76.0% |
| Hybrid | 69.0% | 7.2% | 47.6% | 62.0% |
| **Hybrid + glossary** | **90.0%** | **9.6%** | **65.5%** | **86.0%** |
| App pipeline | 96.0% | 9.5% | - | - |

The glossary maps colloquial Egyptian terms to legal terminology and reserves search places for the additional articles it finds. On these **50 development questions**, glossary lookup increased BM25 Recall@10 from **57% to 84%** and Hybrid Recall@10 from **69% to 90%**.

The question set and expected articles were drafted with AI assistance and still need human legal review. These numbers reflect retrieval performance, not answer correctness. They were measured on the development set and may be lower on unseen questions. The app pipeline sent 10.9 articles per question on average.

---

# ⚠️ Limitations

* **Answers may vary:** asking the same question again can give a different analysis or cite different articles.
* **Not legal advice:** check the article text shown in the report, and consult a lawyer for important decisions.
* **Groq API limits:** the free plan has per-minute and daily limits.
* **Scope:** covers Labor Law No. 14 of 2025 only, without ministerial decrees or court rulings.
* **Privacy:** questions are sent to Groq, so avoid personal data.

---

# 🔮 Future Improvements

**Retrieval**
* Compare larger embedding models (e.g. `multilingual-e5-base`) on the same questions.
* Add a re-ranking model after hybrid retrieval.
* Extend the colloquial-to-legal glossary and cover additional edge cases.

**Accuracy and consistency**
* Have a legal expert verify the evaluation set and score the answers.
* Run each question several times and measure how much the cited articles change.
* Add the executive regulations, ministerial decrees and court rulings.

**Reliability and product**
* Handle rate limits with a clear message, caching and a fallback model.
* Keep conversation history so users can ask follow-up questions.
* Add voice input in Egyptian Arabic.

---

# 📚 About the Challenge

This project was developed as part of the [**Tips Hindawi**](https://www.tipshindawi.com/) **Challenge (December) 2026**.

[Tips Hindawi](https://www.tipshindawi.com/) is the internships department of [**Edrak for Ai**](https://edrak4ai.com/en), and the challenge encourages participants to build real-world projects, apply practical skills, and showcase their work through GitHub.

For more information about the challenge, training programs, and upcoming batches, visit the official [Tips Hindawi](https://www.tipshindawi.com/) website.

---

# 📄 License

This project is shared for educational and portfolio purposes.
