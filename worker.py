"""
Queue Worker - processes analysis jobs from the database queue.
Run this in a separate terminal: python worker.py
"""
import os
import time
import json
from datetime import datetime
from dotenv import load_dotenv
load_dotenv()

from sqlalchemy.orm import Session
from database import SessionLocal, AnalysisResult, JobQueue, init_db
from langchain_groq import ChatGroq
from langchain_community.document_loaders import PyPDFLoader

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

def process_job(db: Session, job: JobQueue):
    """Process a single job from the queue"""
    print(f"[Worker] Processing job {job.id} - {job.filename}")

    # Mark as processing
    job.status = "processing"
    job.updated_at = datetime.utcnow()
    db.commit()

    try:
        # Read PDF
        pdf_text = read_pdf(job.filename)

        # Analyze
        analysis = analyze_document(pdf_text, job.query)

        # Save result to database
        result = AnalysisResult(
            filename=job.filename,
            query=job.query,
            analysis=json.dumps(analysis),
            status="completed"
        )
        db.add(result)
        db.flush()

        # Mark job as completed
        job.status = "completed"
        job.result_id = result.id
        job.updated_at = datetime.utcnow()
        db.commit()

        print(f"[Worker] ✅ Job {job.id} completed successfully")

    except Exception as e:
        # Mark job as failed
        job.status = "failed"
        job.error = str(e)
        job.updated_at = datetime.utcnow()
        db.commit()
        print(f"[Worker] ❌ Job {job.id} failed: {e}")

    finally:
        # Clean up uploaded file
        if os.path.exists(job.filename):
            try:
                os.remove(job.filename)
            except:
                pass

def run_worker():
    """Main worker loop - polls database queue for pending jobs"""
    init_db()
    print("[Worker] 🚀 Worker started - polling for jobs...")

    while True:
        db = SessionLocal()
        try:
            # Get next pending job
            job = db.query(JobQueue).filter(
                JobQueue.status == "pending"
            ).order_by(JobQueue.created_at).first()

            if job:
                process_job(db, job)
            else:
                time.sleep(2)  # Wait 2 seconds before polling again

        except Exception as e:
            print(f"[Worker] Error: {e}")
            time.sleep(2)
        finally:
            db.close()

if __name__ == "__main__":
    run_worker()
