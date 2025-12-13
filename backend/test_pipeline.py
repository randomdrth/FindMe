"""
Test script for running the FindMe pipeline with JSON input.

This allows testing the pipeline with a pre-parsed resume JSON file,
skipping the PDF parsing step.
"""

import json
import argparse
import logging
from pathlib import Path
from typing import Dict, Any, Optional

from dotenv import load_dotenv

from backend.crewai.crew import create_findme_crew

load_dotenv(".venv/.env")

logging.basicConfig(
    level=logging.INFO,
    format="[%(levelname)s] %(message)s",
)


def run_pipeline_from_json(
    resume_json_path: str,
    search_online_emails: bool = False,
    max_job_titles: int = 3,
    max_profiles_per_job: int = 3,
    output_dir: Optional[str] = None
) -> Dict[str, Any]:
    """
    Run the pipeline starting from a JSON resume file (skips PDF parsing).
    
    Args:
        resume_json_path: Path to JSON file with resume data
        search_online_emails: Whether to search online for emails
        max_job_titles: Maximum number of job titles to process
        max_profiles_per_job: Maximum profiles per job
        output_dir: Optional directory to save outputs
    
    Returns:
        Dictionary containing pipeline results
    """
    logging.info("=" * 80)
    logging.info("Starting FindMe Pipeline Test (from JSON)")
    logging.info("=" * 80)
    
    # Load resume JSON
    logging.info(f"\nLoading resume JSON from: {resume_json_path}")
    with open(resume_json_path, "r", encoding="utf-8") as f:
        resume_data = json.load(f)
    
    logging.info(f"✓ Loaded resume with {len(resume_data.get('skills', []))} skills")
    
    # Create a dummy PDF path (won't be used since we skip task 1)
    dummy_pdf_path = resume_json_path.replace(".json", ".pdf")
    
    # Create crew and get context
    crew, context = create_findme_crew(
        resume_path=dummy_pdf_path,
        search_online_emails=search_online_emails,
        max_job_titles=max_job_titles,
        max_profiles_per_job=max_profiles_per_job,
        output_dir=output_dir
    )
    
    # Skip task 1 (PDF parsing) and inject resume_data directly
    context["resume_data"] = resume_data
    
    # Execute tasks starting from task 2
    logging.info("\nSkipping PDF parsing (using provided JSON)...")
    
    # Execute remaining tasks (2-7) using stored execution functions
    task_executors = [
        None,  # Skip task 1 (PDF parsing)
        context.get("_execute_task2"),
        context.get("_execute_task3"),
        context.get("_execute_task4"),
        context.get("_execute_task5"),
        context.get("_execute_task6"),
        context.get("_execute_task7"),
    ]
    
    for i, execute_func in enumerate(task_executors[1:], 2):  # Start from task 2
        if execute_func:
            try:
                logging.info(f"\n[Step {i}/7] Executing task: {crew.tasks[i-1].description[:60]}...")
                result = execute_func()
                logging.info(f"✓ Task {i} completed")
            except Exception as e:
                logging.error(f"✗ Task {i} failed: {e}")
                raise
        else:
            logging.warning(f"Task {i} has no executor function, skipping")
    results = {
        "resume_data": context.get("resume_data"),
        "job_titles": context.get("job_titles", []),
        "job_listings": context.get("normalized_jobs", []),
        "profiles": context.get("profiles", []),
        "emails": context.get("generated_emails", []),
    }
    
    # Save outputs if output_dir is provided
    if output_dir:
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        with open(output_path / "resume_data.json", "w") as f:
            json.dump(context.get("resume_data", {}), f, indent=2)
        
        with open(output_path / "job_titles.json", "w") as f:
            json.dump({"job_titles": context.get("job_titles", [])}, f, indent=2)
        
        with open(output_path / "normalized_jobs.json", "w") as f:
            json.dump(context.get("normalized_jobs", []), f, indent=2)
        
        with open(output_path / "profiles.json", "w") as f:
            json.dump(context.get("profiles", []), f, indent=2)
        
        with open(output_path / "generated_emails.json", "w") as f:
            json.dump(context.get("generated_emails", []), f, indent=2)
        
        logging.info(f"\n✓ Saved all outputs to {output_dir}")
    
    logging.info("\n" + "=" * 80)
    logging.info("Pipeline Test Complete!")
    logging.info("=" * 80)
    
    return results


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Test the FindMe pipeline with a JSON resume file."
    )
    parser.add_argument(
        "--resume_json",
        type=str,
        required=True,
        help="Path to JSON file with resume data (e.g., test_files/test_resume.json).",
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
    
    results = run_pipeline_from_json(
        resume_json_path=args.resume_json,
        search_online_emails=args.search_online_emails,
        max_job_titles=args.max_job_titles,
        max_profiles_per_job=args.max_profiles_per_job,
        output_dir=args.output_dir
    )
    
    # Print summary
    print("\n" + "=" * 80)
    print("PIPELINE TEST SUMMARY")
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

