from fastapi import FastAPI, File, UploadFile, Form, HTTPException, Depends
from sqlalchemy.orm import Session
import os
import uuid
import json
from dotenv import load_dotenv
load_dotenv()

from langchain_groq import ChatGroq
from langchain_community.document_loaders import PyPDFLoader
from database import init_db, get_db, AnalysisResult, JobQueue

app = FastAPI(title="Financial Document Analyzer")

# Initialize database on startup
@app.on_event("startup")
def startup():
    init_db()

# Initialize LLM
llm = ChatGroq(
    model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
    api_key=os.getenv("GROQ_API_KEY")
)

def read_pdf(file_path: str) -> str:
    docs = PyPDFLoader(file_path=file_path).load()
    full_report = ""
    for data in docs:
        content = data.page_content
        while "\n\n" in content:
            content = content.replace("\n\n", "\n")
        full_report += content + "\n"
    return full_report

def analyze_document(pdf_text: str, query: str) -> dict:
    prompt = f"""You are a Senior Financial Analyst with 15+ years of experience.

Here is the financial document content:
{pdf_text[:8000]}

User Query: {query}

Respond ONLY with a valid JSON object in this exact format, no extra text:
{{
  "key_financial_highlights": {{
    "total_revenue": "$X.XB (X% YoY)",
    "operating_income": "$X.XB (X% YoY)",
    "net_income": "$X.XB (X% YoY)",
    "operating_margin": "X.X% (X bp YoY)",
    "free_cash_flow": "$X.XB (X% YoY)"
  }},
  "investment_insights": [
    "insight 1",
    "insight 2",
    "insight 3",
    "insight 4"
  ],
  "risk_factors": [
    "risk 1",
    "risk 2",
    "risk 3",
    "risk 4"
  ],
  "overall_assessment": "2-3 sentence summary of financial position and outlook",
  "disclaimer": "This is for informational purposes only. Consult a licensed financial advisor before making investment decisions."
}}

Use ONLY real data from the document. Return valid JSON only, no markdown, no extra text."""

    response = llm.invoke(prompt)
    content = response.content.strip()
    if content.startswith("```"):
        content = content.split("```")[1]
        if content.startswith("json"):
            content = content[4:]
    content = content.strip()
    return json.loads(content)

# ─────────────────────────────────────────────
# ENDPOINT 1: Sync analysis (instant response)
# ─────────────────────────────────────────────
@app.get("/")
async def root():
    return {"message": "Financial Document Analyzer API is running"}

@app.post("/analyze")
async def analyze(
    file: UploadFile = File(...),
    query: str = Form(default="Analyze this financial document for investment insights"),
    db: Session = Depends(get_db)
):
    """Analyze financial document - instant response"""
    file_id = str(uuid.uuid4())
    file_path = f"data/financial_document_{file_id}.pdf"

    try:
        os.makedirs("data", exist_ok=True)

        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)

        if not query or query.strip() == "":
            query = "Analyze this financial document for investment insights"

        pdf_text = read_pdf(file_path)
        analysis = analyze_document(pdf_text, query.strip())

        # Save to database
        result = AnalysisResult(
            filename=file.filename,
            query=query,
            analysis=json.dumps(analysis),
            status="completed"
        )
        db.add(result)
        db.commit()
        db.refresh(result)

        return {
            "status": "success",
            "result_id": result.id,
            "query": query,
            "analysis": analysis,
            "file_processed": file.filename,
            "created_at": result.created_at.isoformat()
        }

    except Exception as e:
        import traceback
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")

    finally:
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except:
                pass

# ─────────────────────────────────────────────
# ENDPOINT 2: Async queue (for concurrent requests)
# ─────────────────────────────────────────────
@app.post("/analyze/queue")
async def analyze_queue(
    file: UploadFile = File(...),
    query: str = Form(default="Analyze this financial document for investment insights"),
    db: Session = Depends(get_db)
):
    """Submit analysis job to queue - returns job_id immediately.
    Run worker.py separately to process jobs."""
    file_id = str(uuid.uuid4())
    file_path = f"data/financial_document_{file_id}.pdf"

    os.makedirs("data", exist_ok=True)
    with open(file_path, "wb") as f:
        content = await file.read()
        f.write(content)

    if not query or query.strip() == "":
        query = "Analyze this financial document for investment insights"

    # Add job to queue
    job = JobQueue(
        filename=file_path,
        query=query.strip(),
        status="pending"
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    return {
        "status": "queued",
        "job_id": job.id,
        "message": "Job submitted. Use /job/{job_id} to check status.",
        "query": query,
        "file_processed": file.filename,
        "created_at": job.created_at.isoformat()
    }

# ─────────────────────────────────────────────
# ENDPOINT 3: Check job status
# ─────────────────────────────────────────────
@app.get("/job/{job_id}")
async def get_job_status(job_id: str, db: Session = Depends(get_db)):
    """Check status of a queued analysis job"""
    job = db.query(JobQueue).filter(JobQueue.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    response = {
        "job_id": job.id,
        "status": job.status,
        "query": job.query,
        "created_at": job.created_at.isoformat(),
        "updated_at": job.updated_at.isoformat() if job.updated_at else None
    }

    if job.status == "completed" and job.result_id:
        result = db.query(AnalysisResult).filter(AnalysisResult.id == job.result_id).first()
        if result:
            response["analysis"] = json.loads(result.analysis)

    if job.status == "failed":
        response["error"] = job.error

    return response

# ─────────────────────────────────────────────
# ENDPOINT 4: Get all past results from DB
# ─────────────────────────────────────────────
@app.get("/results")
async def get_all_results(db: Session = Depends(get_db)):
    """Get all past analysis results from database"""
    results = db.query(AnalysisResult).order_by(AnalysisResult.created_at.desc()).all()
    return {
        "total": len(results),
        "results": [
            {
                "id": r.id,
                "filename": r.filename,
                "query": r.query,
                "analysis": json.loads(r.analysis),
                "created_at": r.created_at.isoformat()
            }
            for r in results
        ]
    }

# ─────────────────────────────────────────────
# ENDPOINT 5: Get single result by ID
# ─────────────────────────────────────────────
@app.get("/results/{result_id}")
async def get_result(result_id: str, db: Session = Depends(get_db)):
    """Get a specific analysis result by ID"""
    result = db.query(AnalysisResult).filter(AnalysisResult.id == result_id).first()
    if not result:
        raise HTTPException(status_code=404, detail="Result not found")
    return {
        "id": result.id,
        "filename": result.filename,
        "query": result.query,
        "analysis": json.loads(result.analysis),
        "created_at": result.created_at.isoformat()
    }

# ─────────────────────────────────────────────
# ENDPOINT 6: Delete a result
# ─────────────────────────────────────────────
@app.delete("/results/{result_id}")
async def delete_result(result_id: str, db: Session = Depends(get_db)):
    """Delete a specific analysis result"""
    result = db.query(AnalysisResult).filter(AnalysisResult.id == result_id).first()
    if not result:
        raise HTTPException(status_code=404, detail="Result not found")
    db.delete(result)
    db.commit()
    return {"status": "deleted", "id": result_id}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
