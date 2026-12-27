# 🚀 [Tips Hindawi](https://www.tipshindawi.com/) Challenge (June–July) 2026

> 🏆 This repository is my official submission for the [ **Tips Hindawi** ](https://www.tipshindawi.com/) **Challenge (June–July) 2026**.

## 👤 Participant

| Field            | Value                                |
| ---------------- | ------------------------------------ |
| Full Name        |  Shorouq Tareq Ahmed Abouelnaga                                    |
| Project Name     | Egyptian Labor Law Reasoning System  |
| GitHub Username  |    Shorouqtareq982                                  |
| Challenge Batch  | december 2026                       |
| Training Program | Large Language Models (LLMs) Program |
| Organization     | [**Edrak for Ai**](https://edrak4ai.com/en)                         |

---

# 📖 Project Overview

**Egyptian Labor Law Reasoning System** is an Arabic-first, multi-agent, RAG-based legal assistant built on Egyptian Labor Law No. 14 of 2025. A worker or an employer describes a problem in Egyptian Arabic, and the system analyzes the case, retrieves the related articles, builds a structured analysis for both sides, and checks its citations against the sources.

```mermaid
flowchart TD
    subgraph OFF[Offline - Knowledge Preparation]
        PDF[Law PDF] --> Loader[PyMuPDF position-based loader] --> Clean[Arabic cleaning] --> Split[Article-aware split] --> Emb[E5 embeddings] --> DB[(FAISS index)]
    end
    subgraph ON[Online - LangGraph]
        A[case_analyzer] -->|out of scope| O[out_of_scope]
        A -->|missing info| Q[request_missing_information]
        A --> R[legal_researcher] --> S[legal_reasoner] --> C[critical_reviewer]
        C -->|fail, one retry| S
        C --> G[generate_report]
    end
    DB -.-> R
```

> ⚠️ This is an assistive tool, not legal advice.

---

# ✨ Features

* **Four specialized agents:** Case Analyzer, Legal Researcher, Legal Reasoner and Critical Reviewer, orchestrated with LangGraph.
* **Colloquial input:** the researcher rewrites Egyptian Arabic into formal legal search queries.
* **Hybrid, article-aware retrieval:** the law is split on article boundaries; semantic (FAISS) and keyword (BM25) results from several queries are merged with Reciprocal Rank Fusion, plus the neighbouring articles of the best hits.
* **Citation checking:** code verifies that every cited article was actually retrieved, then an LLM reviews the reasoning. A failed review triggers one retry.
* **Original article text:** the report takes article text and page numbers from the database, not from the model.
* **Clarifying questions:** the system asks for essential missing details before analyzing.
* **Structured report:** a fixed Pydantic schema, downloadable as JSON, with a formal analysis and a colloquial summary.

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
.\.venv\Scripts\python -m tests.evaluate_retrieval     # retrieval check
```

---

# 📸 Demo

_Screenshots and demo video to be added._

---

# 📈 Results

* Extracted all **298 law articles** and **13 promulgation articles** from the Official Gazette PDF.
* Solved Arabic extraction problems (reversed digits, displaced letters) by rebuilding lines from glyph positions.
* **11 automated tests** pass, covering text cleaning, splitting, extraction from the real PDF, and the workflow routes (using a fake LLM and fake embeddings).
* Retrieval accuracy and answer quality with the real models have not been evaluated yet.

**Limitations**

* Covers Law No. 14 of 2025 only, without ministerial decrees or court rulings.
* The citation check confirms that an article was retrieved, not that it was interpreted correctly.
* Retrieval may miss a relevant article.
* The extraction was tuned on the Official Gazette PDF; other files need checking.
* Case descriptions are sent to Groq, so avoid names and personal data.
* Groq free-plan rate limits restrict how many cases can be analyzed.

---

# 🔮 Future Improvements

* Measure retrieval hit rate on a labeled set of legal questions.
* Add the executive regulations and ministerial decrees to the knowledge base.
* Add a re-ranking model after hybrid retrieval.

---

# 📚 About the Challenge

This project was developed as part of the [**Tips Hindawi**](https://www.tipshindawi.com/) **Challenge (June–July) 2026**.

[Tips Hindawi](https://www.tipshindawi.com/) is the internships department of [**Edrak for Ai**](https://edrak4ai.com/en), and the challenge encourages participants to build real-world projects, apply practical skills, and showcase their work through GitHub.

For more information about the challenge, training programs, and upcoming batches, visit the official [Tips Hindawi](https://www.tipshindawi.com/) website.

---

# 📄 License

This project is shared for educational and portfolio purposes.
