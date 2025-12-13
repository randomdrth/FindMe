"""
FastAPI application for FindMe pipeline.

Single endpoint that accepts a resume and returns generated outreach emails.
"""

import os
import tempfile
import logging
from typing import List, Dict, Any, Optional
from pathlib import Path

from fastapi import FastAPI, File, UploadFile, HTTPException, Form
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

from backend.crewai.crew import run_crew_pipeline

load_dotenv(".venv/.env")

logging.basicConfig(
    level=logging.INFO,
    format="[%(levelname)s] %(message)s",
)

app = FastAPI(
    title="FindMe Pipeline API",
    description="Automated job outreach email generation pipeline",
    version="1.0.0"
)

# Add CORS middleware to allow frontend to call the API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, replace with specific frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class EmailResponse(BaseModel):
    """Response model for a single generated email."""
    contact_name: str
    subject: str
    email_content: str
    email_address: str


class PipelineResponse(BaseModel):
    """Response model for the pipeline results."""
    emails: List[EmailResponse]
    total_emails: int


@app.post("/generate-emails")
async def generate_emails(
    resume: UploadFile = File(..., description="Resume PDF file"),
    search_online_emails: bool = Form(False, description="Search online for emails via ScrapingDog"),
    max_job_titles: int = Form(3, description="Maximum number of job titles to process"),
    max_profiles_per_job: int = Form(3, description="Maximum profiles to find per job")
) -> PipelineResponse:
    """
    Generate cold outreach emails from a resume.
    
    This endpoint runs the complete FindMe pipeline:
    1. Parses the resume
    2. Infers relevant job titles
    3. Searches for job positions
    4. Normalizes job listings
    5. Finds relevant people at companies
    6. Resolves email addresses
    7. Generates personalized outreach emails
    
    Returns a list of generated emails with contact name, subject, email content, and email address.
    """
    # Validate file type
    if not resume.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="File must be a PDF")
    
    # Save uploaded file to temporary location
    with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_file:
        try:
            # Write uploaded file content
            content = await resume.read()
            tmp_file.write(content)
            tmp_file_path = tmp_file.name
            
            logging.info(f"Processing resume: {resume.filename}")
            
            # Run the pipeline
            results = run_crew_pipeline(
                resume_path=tmp_file_path,
                search_online_emails=search_online_emails,
                max_job_titles=max_job_titles,
                max_profiles_per_job=max_profiles_per_job,
                output_dir=None  # Don't save intermediate files for API
            )
            
            # Format response
            email_responses = []
            for email in results.get("emails", []):
                email_responses.append(EmailResponse(
                    contact_name=email.get("contact_name", "Unknown"),
                    subject=email.get("subject", ""),
                    email_content=email.get("body", ""),
                    email_address=email.get("email_selected", "")
                ))
            
            return PipelineResponse(
                emails=email_responses,
                total_emails=len(email_responses)
            )
            
        except Exception as e:
            logging.error(f"Pipeline error: {e}")
            raise HTTPException(status_code=500, detail=f"Pipeline execution failed: {str(e)}")
        
        finally:
            # Clean up temporary file
            if os.path.exists(tmp_file_path):
                os.unlink(tmp_file_path)


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

