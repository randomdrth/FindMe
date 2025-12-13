"""
CrewAI tasks for the FindMe pipeline.

Each task defines what needs to be accomplished and references the context.
Tasks will be executed by agents using tools.
"""

import logging
from typing import Dict, Any
from crewai import Task

logging.basicConfig(level=logging.INFO)


def create_resume_parsing_task(
    agent,
    resume_path: str
) -> Task:
    """
    Task 1: Parse resume PDF to structured JSON.
    
    Input: resume_path (str)
    Output: canonical_resume (Dict) with skills, experience, education, seniority_level
    """
    return Task(
        description=f"Parse the resume PDF file located at '{resume_path}' using the parse_resume_pdf tool. Extract structured information including skills, experience, education, and seniority level. Store the result in context as 'resume_data'.",
        agent=agent,
        expected_output="A dictionary (JSON) containing: skills (list), experience (list), education (list), extracted_titles (list), and seniority_level (string or null). The result should be stored in context['resume_data'].",
    )


def create_role_inference_task(
    agent
) -> Task:
    """
    Task 2: Infer job titles from resume.
    
    Input: resume_data (Dict) from context
    Output: job_titles (List[str]) and role_mapping (Dict) stored in context
    """
    return Task(
        description="Use the infer_job_titles tool with the resume_data from context to analyze the parsed resume and infer realistic, industry-aligned job titles. Extract job titles from the mappings and store them in context as 'job_titles' (list) and 'role_mapping' (dict).",
        agent=agent,
        expected_output="A dictionary containing 'canonical_roles' (list of strings) and 'mappings' (list of dicts with canonical_role, confidence, reasoning, source). Store 'job_titles' as a list of strings in context.",
    )


def create_job_search_task(
    agent,
    max_job_titles: int = 3
) -> Task:
    """
    Task 3: Query job positions.
    
    Input: job_titles (List[str]) from context
    Output: all_positions (List[Dict]) - raw search results stored in context
    """
    return Task(
        description=f"Use the search_job_positions tool for each job title in context['job_titles'] (limit to first {max_job_titles}). Query job search APIs to find open positions. Collect all results and store them in context as 'raw_positions' (list of search result dictionaries).",
        agent=agent,
        expected_output="A list of dictionaries stored in context['raw_positions'], each containing 'organic_results' (list of search result objects with title, snippet, link, etc.)",
    )


def create_job_normalization_task(
    agent
) -> Task:
    """
    Task 4: Normalize job listings.
    
    Input: raw_positions (List[Dict]) from context
    Output: normalized_jobs (List[Dict]) stored in context
    """
    return Task(
        description="Use the normalize_job_listings tool for each entry in context['raw_positions']. Parse and normalize raw job listings into structured JSON format. Extract company_name, role_title, department, required_skills, seniority, and role_summary for each job. Store all normalized jobs in context as 'normalized_jobs' (list).",
        agent=agent,
        expected_output="A list of dictionaries stored in context['normalized_jobs'], each containing: company_name, role_title, department, required_skills (list), seniority, and role_summary",
    )


def create_people_finding_task(
    agent,
    max_profiles_per_job: int = 3
) -> Task:
    """
    Task 5: Find relevant people at companies.
    
    Input: normalized_jobs (List[Dict]) from context
    Output: all_profiles (List[Dict]) with target_job attached, stored in context
    """
    return Task(
        description=f"For each normalized job in context['normalized_jobs'], use find_people_at_company tool with company_name and role_title. Then use parse_profiles tool to parse results, and prioritize_profiles tool to prioritize. Attach target_job to each profile and limit to {max_profiles_per_job} profiles per job. Store all profiles in context as 'profiles' (list).",
        agent=agent,
        expected_output="A list of profile dictionaries stored in context['profiles'], each containing: name, company, role, link, snippet, and target_job (the normalized job dictionary)",
    )


def create_email_resolution_task(
    agent,
    search_online_emails: bool = False
) -> Task:
    """
    Task 6: Resolve email addresses.
    
    Input: profiles (List[Dict]) from context
    Output: resolved_profiles (List[Dict]) with email info, stored in context
    """
    search_note = "with online search enabled" if search_online_emails else "using permutations"
    return Task(
        description=f"Use the resolve_emails tool for each profile in context['profiles'] {search_note}. Resolve email addresses using existing data, online search (if enabled), or generating common email format permutations. Store resolved profiles in context as 'resolved_profiles' (list).",
        agent=agent,
        expected_output="A list of profile dictionaries stored in context['resolved_profiles'], each with added fields: email_source, email_candidates (list), and email_selected",
    )


def create_email_generation_task(
    agent
) -> Task:
    """
    Task 7: Generate cold outreach emails.
    
    Input: resolved_profiles (List[Dict]), resume_data (Dict) from context
    Output: generated_emails (List[Dict]) with subject and body, stored in context
    """
    return Task(
        description="Use the generate_outreach_email tool for each profile in context['resolved_profiles']. Generate professional, personalized cold outreach emails using context['resume_data'] and each profile's target_job. Each email must mention the candidate's university, express interest in the specific role, and explain why the candidate is a good fit based on skills alignment. Add metadata (contact_name, contact_company, job_title, job_company) to each result. Store all generated emails in context as 'generated_emails' (list).",
        agent=agent,
        expected_output="A list of dictionaries stored in context['generated_emails'], each containing: email_source, email_candidates, email_selected, subject, body, contact_name, contact_company, job_title, and job_company",
    )

