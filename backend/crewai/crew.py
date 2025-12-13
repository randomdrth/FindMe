"""
CrewAI Crew for the FindMe pipeline.

Orchestrates all agents and tasks in sequential execution.
Uses direct function execution to preserve existing business logic.
"""

import os
import json
import logging
from typing import Dict, Any, Optional
from pathlib import Path
from crewai import Crew, Process, Task

from dotenv import load_dotenv

from backend.crewai.agents import (
    create_resume_parser_agent,
    create_role_inference_agent,
    create_job_search_agent,
    create_job_normalizer_agent,
    create_people_finder_agent,
    create_email_resolver_agent,
    create_outreach_writer_agent,
)

# Import existing business logic for direct execution
from backend.parsers.resume_parser import extract_pdf_text, parse_resume, to_canonical
from backend.generators.role_generator import generate_roles
from backend.search.positions import search_positions
from backend.parsers.positions_parser import parse_and_normalize_positions
from backend.search.profiles import search_profiles
from backend.parsers.profiles_parser import parse_profiles_from_json
from backend.resolvers.email_resolver import resolve_emails_for_profiles, prioritize_relevant_people
from backend.generators.email_generator import llm_generate_email

load_dotenv(".venv/.env")

logging.basicConfig(
    level=logging.INFO,
    format="[%(levelname)s] %(message)s",
)


def create_findme_crew(
    resume_path: str,
    search_online_emails: bool = False,
    max_job_titles: int = 3,
    max_profiles_per_job: int = 3,
    output_dir: Optional[str] = None
) -> Crew:
    """
    Create and configure the FindMe CrewAI crew.
    
    Args:
        resume_path: Path to resume PDF file
        search_online_emails: Whether to search online for emails
        max_job_titles: Maximum number of job titles to process
        max_profiles_per_job: Maximum profiles per job
        output_dir: Optional directory to save outputs
    
    Returns:
        Configured Crew instance with context attached
    """
    # Shared context for passing data between tasks
    context: Dict[str, Any] = {
        "resume_path": resume_path,
        "search_online_emails": search_online_emails,
        "max_job_titles": max_job_titles,
        "max_profiles_per_job": max_profiles_per_job,
        "output_dir": output_dir,
    }
    
    # Create agents
    resume_agent = create_resume_parser_agent()
    role_agent = create_role_inference_agent()
    search_agent = create_job_search_agent()
    normalizer_agent = create_job_normalizer_agent()
    people_agent = create_people_finder_agent()
    email_resolver_agent = create_email_resolver_agent()
    writer_agent = create_outreach_writer_agent()
    
    # Create tasks - execution functions stored separately
    # Task 1: Parse Resume
    def execute_task1():
        pdf_text = extract_pdf_text(resume_path)
        parsed_resume = parse_resume(pdf_text)
        canonical_resume = to_canonical(parsed_resume)
        context["resume_data"] = canonical_resume
        logging.info(f"Parsed resume with {len(canonical_resume.get('skills', []))} skills")
        return json.dumps(canonical_resume, indent=2)
    
    task1 = Task(
        description=f"Parse the resume PDF file located at '{resume_path}' and extract structured information including skills, experience, education, and seniority level.",
        agent=resume_agent,
        expected_output="A JSON string containing: skills (list), experience (list), education (list), extracted_titles (list), and seniority_level (string or null)",
    )
    # Store execution function in context for later use
    context["_execute_task1"] = execute_task1
    
    # Task 2: Infer Roles
    def execute_task2():
        resume_data = context.get("resume_data")
        if not resume_data:
            raise ValueError("resume_data not found in context")
        role_mapping = generate_roles(resume_data)
        job_titles = [m["canonical_role"] for m in role_mapping["mappings"][:max_job_titles]]
        context["job_titles"] = job_titles
        context["role_mapping"] = role_mapping
        logging.info(f"Generated {len(job_titles)} job titles")
        return json.dumps(role_mapping, indent=2)
    
    task2 = Task(
        description="Analyze the parsed resume data to infer realistic, industry-aligned job titles that match the candidate's skills, education, and experience.",
        agent=role_agent,
        expected_output="A JSON string containing 'canonical_roles' (list of strings) and 'mappings' (list of dicts with canonical_role, confidence, reasoning, source)",
    )
    context["_execute_task2"] = execute_task2
    
    # Task 3: Search Jobs
    def execute_task3():
        job_titles = context.get("job_titles", [])
        if not job_titles:
            raise ValueError("job_titles not found in context")
        all_positions = []
        for job_title in job_titles[:max_job_titles]:
            try:
                positions_result = search_positions(
                    title=job_title,
                    season="",
                    role="",
                    year="2025",
                    output_file=None
                )
                if positions_result and positions_result.get("organic_results"):
                    all_positions.append(positions_result)
            except Exception as e:
                logging.warning(f"Failed to query positions for {job_title}: {e}")
                continue
        context["raw_positions"] = all_positions
        return f"Found {len(all_positions)} position search results"
    
    task3 = Task(
        description=f"Query job search APIs for each inferred job title (limit to first {max_job_titles}) to find open positions.",
        agent=search_agent,
        expected_output="A summary string indicating how many position search results were found",
    )
    context["_execute_task3"] = execute_task3
    
    # Task 4: Normalize Jobs
    def execute_task4():
        raw_positions = context.get("raw_positions", [])
        if not raw_positions:
            raise ValueError("raw_positions not found in context")
        normalized_jobs = []
        for positions_result in raw_positions:
            try:
                parsed_positions = parse_and_normalize_positions(positions_result)
                normalized_jobs.extend(parsed_positions)
            except Exception as e:
                logging.warning(f"Failed to normalize positions: {e}")
                continue
        context["normalized_jobs"] = normalized_jobs
        logging.info(f"Normalized {len(normalized_jobs)} job listings")
        return json.dumps(normalized_jobs, indent=2)
    
    task4 = Task(
        description="Parse and normalize raw job listings into structured JSON format. Extract company_name, role_title, department, required_skills, seniority, and role_summary for each job.",
        agent=normalizer_agent,
        expected_output="A JSON string containing a list of dictionaries, each with: company_name, role_title, department, required_skills (list), seniority, and role_summary",
    )
    context["_execute_task4"] = execute_task4
    
    # Task 5: Find People
    def execute_task5():
        normalized_jobs = context.get("normalized_jobs", [])
        if not normalized_jobs:
            raise ValueError("normalized_jobs not found in context")
        all_profiles = []
        for job in normalized_jobs[:max_job_titles]:
            try:
                company_name = job.get("company_name", "")
                if not company_name:
                    continue
                role_title = job.get("role_title", "")
                search_position = role_title or "hiring manager"
                query_result = search_profiles(
                    company=company_name,
                    position=search_position,
                    output_file=None
                )
                if not query_result:
                    continue
                profiles = parse_profiles_from_json(query_result)
                if not profiles:
                    continue
                prioritized_profiles = prioritize_relevant_people(profiles)
                for profile in prioritized_profiles[:max_profiles_per_job]:
                    profile["target_job"] = job
                    all_profiles.append(profile)
            except Exception as e:
                logging.warning(f"Failed to find people for {job.get('company_name', '')}: {e}")
                continue
        context["profiles"] = all_profiles
        logging.info(f"Found {len(all_profiles)} relevant profiles")
        return json.dumps(all_profiles, indent=2)
    
    task5 = Task(
        description=f"For each normalized job listing (limit to first {max_job_titles}), find relevant people at the company. Prioritize Hiring Managers, Team Leads, and Directors/VPs. Limit to {max_profiles_per_job} profiles per job.",
        agent=people_agent,
        expected_output="A JSON string containing a list of profile dictionaries, each with: name, company, role, link, snippet, and target_job",
    )
    context["_execute_task5"] = execute_task5
    
    # Task 6: Resolve Emails
    def execute_task6():
        profiles = context.get("profiles", [])
        if not profiles:
            raise ValueError("profiles not found in context")
        resolved_profiles = []
        for profile in profiles:
            try:
                company_name = profile.get("target_job", {}).get("company_name", "") or profile.get("company", "")
                if not company_name:
                    continue
                resolved = resolve_emails_for_profiles(
                    [profile],
                    company_name,
                    search_online=search_online_emails
                )
                resolved_profiles.extend(resolved)
            except Exception as e:
                logging.warning(f"Failed to resolve email for {profile.get('name', 'Unknown')}: {e}")
                continue
        context["resolved_profiles"] = resolved_profiles
        logging.info(f"Resolved emails for {len(resolved_profiles)} profiles")
        return json.dumps(resolved_profiles, indent=2)
    
    task6 = Task(
        description=f"Resolve email addresses for each profile. Use existing email data if available, otherwise {'search online' if search_online_emails else 'generate common email format permutations'}.",
        agent=email_resolver_agent,
        expected_output="A JSON string containing a list of profile dictionaries with added fields: email_source, email_candidates (list), and email_selected",
    )
    context["_execute_task6"] = execute_task6
    
    # Task 7: Generate Emails
    def execute_task7():
        resolved_profiles = context.get("resolved_profiles", [])
        resume_data = context.get("resume_data")
        if not resolved_profiles:
            raise ValueError("resolved_profiles not found in context")
        if not resume_data:
            raise ValueError("resume_data not found in context")
        generated_emails = []
        for profile in resolved_profiles:
            try:
                target_job = profile.get("target_job", {})
                if not target_job:
                    continue
                email_info = {
                    "email_source": profile.get("email_source", ""),
                    "email_candidates": profile.get("email_candidates", []),
                    "email_selected": profile.get("email_selected", ""),
                }
                email_result = llm_generate_email(
                    email_info=email_info,
                    contact_info=profile,
                    resume_data=resume_data,
                    job_role=target_job
                )
                email_result["contact_name"] = profile.get("name", "")
                email_result["contact_company"] = profile.get("company", "")
                email_result["job_title"] = target_job.get("role_title", "")
                email_result["job_company"] = target_job.get("company_name", "")
                generated_emails.append(email_result)
            except Exception as e:
                logging.warning(f"Failed to generate email for {profile.get('name', 'Unknown')}: {e}")
                continue
        context["generated_emails"] = generated_emails
        logging.info(f"Generated {len(generated_emails)} emails")
        return json.dumps(generated_emails, indent=2)
    
    task7 = Task(
        description="Generate professional, personalized cold outreach emails for each resolved profile. Each email must mention the candidate's university, express interest in the specific role, and explain why the candidate is a good fit based on skills alignment.",
        agent=writer_agent,
        expected_output="A JSON string containing a list of dictionaries, each with: email_source, email_candidates, email_selected, subject, body, contact_name, contact_company, job_title, and job_company",
    )
    context["_execute_task7"] = execute_task7
    
    # Create crew with sequential processing
    crew = Crew(
        agents=[
            resume_agent,
            role_agent,
            search_agent,
            normalizer_agent,
            people_agent,
            email_resolver_agent,
            writer_agent,
        ],
        tasks=[
            task1,
            task2,
            task3,
            task4,
            task5,
            task6,
            task7,
        ],
        process=Process.sequential,
        verbose=True,
    )
    
    # Return both crew and context (CrewAI doesn't support custom attributes)
    return crew, context


def run_crew_pipeline(
    resume_path: str,
    search_online_emails: bool = False,
    max_job_titles: int = 3,
    max_profiles_per_job: int = 3,
    output_dir: Optional[str] = None
) -> Dict[str, Any]:
    """
    Run the complete pipeline using CrewAI.
    
    Args:
        resume_path: Path to resume PDF file
        search_online_emails: Whether to search online for emails
        max_job_titles: Maximum number of job titles to process
        max_profiles_per_job: Maximum profiles per job
        output_dir: Optional directory to save outputs
    
    Returns:
        Dictionary containing pipeline results
    """
    logging.info("=" * 80)
    logging.info("Starting FindMe CrewAI Pipeline")
    logging.info("=" * 80)
    
    # Create crew and get context
    crew, context = create_findme_crew(
        resume_path=resume_path,
        search_online_emails=search_online_emails,
        max_job_titles=max_job_titles,
        max_profiles_per_job=max_profiles_per_job,
        output_dir=output_dir
    )
    
    # Execute tasks directly using stored execution functions
    # This preserves existing business logic while using CrewAI structure
    task_executors = [
        context.get("_execute_task1"),
        context.get("_execute_task2"),
        context.get("_execute_task3"),
        context.get("_execute_task4"),
        context.get("_execute_task5"),
        context.get("_execute_task6"),
        context.get("_execute_task7"),
    ]
    
    for i, execute_func in enumerate(task_executors, 1):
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
    
    # Extract results from context (context was returned from create_findme_crew)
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
    logging.info("Pipeline Complete!")
    logging.info("=" * 80)
    
    return results
