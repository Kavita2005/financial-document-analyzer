# Financial Document Analyzer

An AI-powered financial document analysis system built with FastAPI, Groq LLM, SQLite database, and a queue worker for concurrent request handling.

---

## Bugs Found and Fixed

| # | File | Bug | Fix |
|---|------|-----|-----|
| 1 | `tools.py` | `Pdf` class undefined | Replaced with `PyPDFLoader` from `langchain_community` |
| 2 | `tools.py` | All tool methods were `async` | Removed `async` - crewAI requires synchronous tools |
| 3 | `tools.py` | Missing `@staticmethod` decorator | Added `@staticmethod` to all methods |
| 4 | `tools.py` | Wrong `SerperDevTool` import path | Changed to `from crewai_tools import SerperDevTool` |
| 5 | `agents.py` | `from crewai.agents import Agent` wrong path | Changed to `from crewai import Agent` |
| 6 | `agents.py` | `llm = llm` circular undefined reference | Replaced with proper `ChatGroq` initialization |
| 7 | `agents.py` | `tool=[...]` wrong parameter name | Changed to `tools=[...]` |
| 8 | `agents.py` | `max_iter=1, max_rpm=1` too restrictive | Changed to `max_iter=5, max_rpm=10` |
| 9 | `agents.py` | Harmful/unprofessional agent goals | Rewrote all goals and backstories professionally |
| 10 | `task.py` | Task name conflicts with FastAPI endpoint | Renamed to `financial_analysis_task` |
| 11 | `task.py` | Tasks instructed agents to fabricate data | Rewrote all task descriptions accurately |
| 12 | `main.py` | `analyze_financial_document` name collision | Renamed endpoint function to `analyze_document` |
| 13 | `main.py` | `reload=True` not supported as script | Removed `reload=True` |
| 14 | `crewai` | Unstable with many dependency conflicts | Replaced with direct Groq LLM integration |

---

## Setup Instructions

### Requirements
- Python 3.11 (required - crewAI needs >=3.10, <3.14)
- Groq API key (free at https://console.groq.com)

### Installation

```bash
# 1. Clone the repository
git clone https://github.com/yourusername/financial-document-analyzer.git
cd financial-document-analyzer

# 2. Create virtual environment
python -m venv venv

# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate

# 3. Install dependencies
pip install fastapi uvicorn python-multipart python-dotenv langchain-groq langchain-community pypdf sqlalchemy

# 4. Create .env file
cp .env.example .env
# Add your GROQ_API_KEY to .env
```

### Environment Variables

Create a `.env` file:
```env
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama-3.3-70b-versatile
```

Get your free Groq API key at: https://console.groq.com

---

## Running the Application

### Option 1: Standard Mode (single server)
```bash
python main.py
```

### Option 2: Queue Mode (concurrent requests)
Open **two terminals**:

**Terminal 1 - Start the API server:**
```bash
python main.py
```

**Terminal 2 - Start the queue worker:**
```bash
python worker.py
```

---

## API Documentation

Base URL: `http://localhost:8000`
Interactive docs: `http://localhost:8000/docs`

### Endpoints

#### `GET /`
Health check.

**Response:**
```json
{"message": "Financial Document Analyzer API is running"}
```

---

#### `POST /analyze`
Upload and analyze a financial PDF document instantly.

**Request:** `multipart/form-data`
- `file` (required): PDF file
- `query` (optional): Analysis question

**Example:**
```bash
curl -X POST "http://localhost:8000/analyze" \
  -F "file=@report.pdf" \
  -F "query=What are the key financial highlights?"
```

**Response:**
```json
{
  "status": "success",
  "result_id": "uuid",
  "query": "What are the key financial highlights?",
  "analysis": {
    "key_financial_highlights": {
      "total_revenue": "$22.5B (-12% YoY)",
      "operating_income": "$0.9B (-42% YoY)",
      "net_income": "$1.2B (-16% YoY)",
      "operating_margin": "4.1% (-219 bp YoY)",
      "free_cash_flow": "$1.3B (-32% YoY)"
    },
    "investment_insights": ["insight 1", "insight 2"],
    "risk_factors": ["risk 1", "risk 2"],
    "overall_assessment": "Summary...",
    "disclaimer": "For informational purposes only..."
  },
  "file_processed": "report.pdf",
  "created_at": "2025-02-26T10:00:00"
}
```

---

#### `POST /analyze/queue`
Submit analysis job to queue for concurrent processing.

**Request:** Same as `/analyze`

**Response:**
```json
{
  "status": "queued",
  "job_id": "uuid",
  "message": "Job submitted. Use /job/{job_id} to check status.",
  "query": "...",
  "file_processed": "report.pdf",
  "created_at": "2025-02-26T10:00:00"
}
```

---

#### `GET /job/{job_id}`
Check status of a queued job.

**Response:**
```json
{
  "job_id": "uuid",
  "status": "completed",
  "query": "...",
  "analysis": {...},
  "created_at": "...",
  "updated_at": "..."
}
```

Status values: `pending` → `processing` → `completed` / `failed`

---

#### `GET /results`
Get all past analysis results from database.

**Response:**
```json
{
  "total": 5,
  "results": [...]
}
```

---

#### `GET /results/{result_id}`
Get a specific result by ID.

---

#### `DELETE /results/{result_id}`
Delete a specific result.

---

## Architecture

```
┌─────────────────┐     ┌──────────────┐     ┌─────────────┐
│   FastAPI App   │────▶│   SQLite DB  │◀────│   Worker    │
│   (main.py)     │     │              │     │ (worker.py) │
└─────────────────┘     └──────────────┘     └─────────────┘
        │                                            │
        ▼                                            ▼
┌─────────────────┐                      ┌─────────────────┐
│   Groq LLM      │                      │   Groq LLM      │
│ (llama-3.3-70b) │                      │ (llama-3.3-70b) │
└─────────────────┘                      └─────────────────┘
```

- **`/analyze`** — Synchronous, processes immediately, saves to DB
- **`/analyze/queue`** — Async, adds to DB job queue, worker picks up and processes
- **`worker.py`** — Polls DB every 2 seconds, processes pending jobs concurrently
- **SQLite DB** — Stores all results and job queue persistently
