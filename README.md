# 🏭 Manufacturing AI Assistant (RAG)

A RAG-powered assistant connected directly to a **manufacturing database**. Ask questions in plain English and get answers grounded in **live production data** — no dashboards, no manual SQL.

> *"How many units did Line 2 produce yesterday?"*
> *"Which machines had the most downtime this week?"*
> *"Show me the defect rate for batch B-1042."*

---

## ✨ Features

- 💬 Natural-language Q&A over manufacturing data
- 🔌 Connects to the live database — answers always reflect current data
- 🧠 Retrieval-Augmented Generation: pulls the relevant schema/records/docs first, then the LLM answers from them (no guessing)
- 🧾 Shows the source data / query behind each answer for traceability
- 🔒 Read-only database access for safety
- 🌐 REST API + chat UI

---

## 🏗️ Architecture

```
                         ┌──────────────────────────┐
 User question ─────────►│  Query router / planner  │
                         └────────────┬─────────────┘
                                      │
              ┌───────────────────────┴───────────────────────┐
              ▼                                               ▼
   ┌─────────────────────┐                        ┌──────────────────────┐
   │ Structured data     │                        │ Unstructured docs    │
   │ LLM → SQL (read-only│                        │ Vector search over   │
   │ on live DB)         │                        │ SOPs, manuals, logs  │
   └──────────┬──────────┘                        └──────────┬───────────┘
              └───────────────────────┬───────────────────────┘
                                      ▼
                         ┌──────────────────────────┐
                         │ LLM answer generation    │
                         │ (grounded in retrieved   │
                         │  rows + docs)            │
                         └────────────┬─────────────┘
                                      ▼
                          Answer + sources / SQL used
```

1. **Retrieve** – The question is matched against the database schema (table/column descriptions) and, for policy/how-to questions, against embedded documents.
2. **Query** – For data questions, the LLM writes a **read-only SQL** query, which is validated and run against the live DB.
3. **Generate** – Results + retrieved context are passed to the LLM, which writes a clear answer and cites the data used.

<!-- TODO: remove the docs/vector branch if your build is DB-only -->

---

## 🧰 Tech Stack

<!-- TODO: confirm — stack below is the typical setup, adjust to match your build -->
- **Python 3.10+**
- **LangChain** – RAG orchestration + SQL agent
- **LLM** – OpenAI GPT / Ollama (Llama 3.1) for local deployment
- **Embeddings + Vector store** – sentence-transformers + FAISS / ChromaDB
- **Database** – PostgreSQL / MySQL / SQL Server via SQLAlchemy
- **FastAPI** – backend API
- **Streamlit / React** – chat interface

---

## 📁 Project Structure

```
manufacturing-ai-assistant/
├── app/
│   ├── main.py               # FastAPI entry point
│   ├── rag/
│   │   ├── retriever.py      # schema + document retrieval
│   │   ├── sql_chain.py      # NL → SQL generation + validation
│   │   └── answer.py         # final grounded answer generation
│   ├── db/
│   │   ├── connection.py     # SQLAlchemy engine (read-only user)
│   │   └── schema_docs.yaml  # table/column descriptions for retrieval
│   └── ingest/
│       └── embed_docs.py     # embed SOPs / manuals into vector store
├── ui/
│   └── chat.py               # chat UI
├── requirements.txt
└── .env.example
```

<!-- TODO: update to the real folder layout -->

---

## 🚀 Getting Started

### 1. Clone and install

```bash
git clone https://github.com/<your-username>/manufacturing-ai-assistant.git
cd manufacturing-ai-assistant
python -m venv venv
# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure environment

Copy `.env.example` to `.env`:

```env
# Database (use a READ-ONLY user)
DATABASE_URL=postgresql://readonly_user:password@localhost:5432/manufacturing

# LLM
OPENAI_API_KEY=sk-...
# or for local
OLLAMA_BASE_URL=http://localhost:11434
LLM_MODEL=llama3.1

# Vector store
VECTOR_DB_PATH=./vectorstore
```

### 3. (Optional) Index documents

```bash
python app/ingest/embed_docs.py --source ./docs
```

### 4. Run

```bash
# Backend
uvicorn app.main:app --reload --port 8000

# Chat UI (new terminal)
streamlit run ui/chat.py
```

Open `http://localhost:8501` and start asking questions.

---

## 🔌 API

**POST** `/ask`

```json
{ "question": "Which machine had the highest downtime last week?" }
```

**Response**

```json
{
  "answer": "Machine CNC-07 had the highest downtime last week at 14.2 hours, mostly from spindle faults.",
  "sql": "SELECT machine_id, SUM(downtime_hours) ... ",
  "sources": ["machine_downtime", "maintenance_logs"]
}
```

---

## 🛡️ Safety & Reliability

- DB connection uses a **read-only** role
- Generated SQL is checked: `SELECT` only, no `DROP / UPDATE / DELETE / INSERT`
- Row limits applied to prevent huge result sets
- Answers include the query used so results can be verified

---

## 💡 Example Questions

- "What was total output per line this month?"
- "List batches with defect rate above 3%."
- "Which shift had the best OEE yesterday?"
- "What is the current stock level of raw material X?"
- "What's the SOP for restarting Line 3 after an emergency stop?"

---

## 🔮 Future Improvements

- Charts generated automatically from query results
- Alerts for anomalies (downtime spikes, defect surges)
- Role-based access per department
- Voice queries from the shop floor

---

## 👤 Author

**Abdul Rafay** — ML / AI Engineer
<!-- TODO: add GitHub / LinkedIn / portfolio links -->

## 📄 License

MIT
