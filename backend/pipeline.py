"""
End-to-end multi-step AI agent pipeline for FindMe using CrewAI.

This pipeline orchestrates the complete workflow:
1. Resume parsing - Extract structured data from PDF resume
2. Generate relevant job titles - Infer job titles based on resume
3. Query job positions - Search for open positions matching titles
4. Normalize job listings - Structure job data into clean JSON
5. Find relevant people - Search for contacts at target companies
6. Extract/infer email addresses - Resolve emails via multiple methods
7. Generate cold outreach emails - Create personalized emails

Usage:
    python pipeline.py --resume resume.pdf --output_dir outputs/
    python pipeline.py --resume resume.pdf --search_online_emails --max_job_titles 5
"""

import argparse
import logging
from typing import Optional
from dotenv import load_dotenv

# Import CrewAI pipeline
from backend.crewai.crew import run_crew_pipeline

# Setup
load_dotenv(".venv/.env")

logging.basicConfig(
    level=logging.INFO,
    format="[%(levelname)s] %(message)s",
)


def run_pipeline(
    resume_path: str,
    search_online_emails: bool = False,
    max_job_titles: int = 3,
    max_profiles_per_job: int = 3,
    output_dir: Optional[str] = None
):
    """
    Run the complete end-to-end pipeline using CrewAI.
    
    This is a wrapper that calls the CrewAI-based pipeline.
    All existing function signatures and outputs are preserved.
    
    Args:
        resume_path: Path to resume PDF file
        search_online_emails: Whether to search online for emails via ScrapingDog
        max_job_titles: Maximum number of job titles to process
        max_profiles_per_job: Maximum number of profiles to find per job
        output_dir: Optional directory to save intermediate outputs
    
    Returns:
        Dictionary containing pipeline results with all generated emails
    """
    return run_crew_pipeline(
        resume_path=resume_path,
        search_online_emails=search_online_emails,
        max_job_titles=max_job_titles,
        max_profiles_per_job=max_profiles_per_job,
        output_dir=output_dir
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the end-to-end FindMe pipeline for automated job outreach."
    )
    parser.add_argument(
        "--resume",
        type=str,
        required=True,
        help="Path to resume PDF file.",
    )
    parser.add_argument(
        "--search_online_emails",
        action="store_true",
        help="Search online for emails via ScrapingDog (slower but more accurate).",
    )
    parser.add_argument(
        "--max_job_titles",
        type=int,
        default=3,
        help="Maximum number of job titles to process (default: 3).",
    )
    parser.add_argument(
        "--max_profiles_per_job",
        type=int,
        default=3,
        help="Maximum number of profiles to find per job (default: 3).",
    )
    parser.add_argument(
        "--output_dir",
        type=str,
        default=None,
        help="Optional directory to save intermediate outputs.",
    )
    args = parser.parse_args()
    
    results = run_pipeline(
        resume_path=args.resume,
        search_online_emails=args.search_online_emails,
        max_job_titles=args.max_job_titles,
        max_profiles_per_job=args.max_profiles_per_job,
        output_dir=args.output_dir
    )
    
    # Print summary
    print("\n" + "=" * 80)
    print("PIPELINE SUMMARY")
    print("=" * 80)
    print(f"Job Titles Generated: {len(results['job_titles'])}")
    print(f"Job Listings Found: {len(results['job_listings'])}")
    print(f"Profiles Found: {len(results['profiles'])}")
    print(f"Emails Generated: {len(results['emails'])}")
    print("\nGenerated Emails:")
    for email in results["emails"]:
        print(f"  - {email.get('contact_name', 'Unknown')} at {email.get('job_company', 'Unknown')}")
        print(f"    Subject: {email.get('subject', 'N/A')}")
        print(f"    Email: {email.get('email_selected', 'N/A')}")
        print(f"    Body:\n{email.get('body', 'N/A')}")
        print()


if __name__ == "__main__":
    main()
