"""
CrewAI tools wrapping existing business logic functions.

These tools allow agents to execute existing pipeline functions.
"""

from typing import Dict, Any, List
from crewai_tools import tool

# Import existing business logic
from backend.parsers.resume_parser import extract_pdf_text, parse_resume, to_canonical
from backend.generators.role_generator import generate_roles
from backend.search.positions import search_positions
from backend.parsers.positions_parser import parse_and_normalize_positions
from backend.search.profiles import search_profiles
from backend.parsers.profiles_parser import parse_profiles_from_json
from backend.resolvers.email_resolver import resolve_emails_for_profiles, prioritize_relevant_people
from backend.generators.email_generator import llm_generate_email


@tool("parse_resume_pdf")
def parse_resume_tool(resume_path: str) -> Dict[str, Any]:
    """
    Parse a resume PDF file and extract structured information.
    
    Args:
        resume_path: Path to the resume PDF file
    
    Returns:
        Canonical resume dictionary with skills, experience, education, seniority_level
    """
    pdf_text = extract_pdf_text(resume_path)
    parsed_resume = parse_resume(pdf_text)
    canonical_resume = to_canonical(parsed_resume)
    return canonical_resume


@tool("infer_job_titles")
def infer_job_titles_tool(resume_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Infer realistic job titles from resume data.
    
    Args:
        resume_data: Canonical resume dictionary
    
    Returns:
        Role mapping dictionary with canonical_roles and mappings
    """
    return generate_roles(resume_data)


@tool("search_job_positions")
def search_job_positions_tool(job_title: str, year: str = "2025") -> Dict[str, Any]:
    """
    Search for job positions matching a job title.
    
    Args:
        job_title: Job title to search for
        year: Year for the search (default: "2025")
    
    Returns:
        Search results dictionary with organic_results
    """
    return search_positions(
        title=job_title,
        season="",
        role="",
        year=year,
        output_file=None
    )


@tool("normalize_job_listings")
def normalize_job_listings_tool(query_result_json: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Normalize raw job listings into structured JSON.
    
    Args:
        query_result_json: Raw search results dictionary
    
    Returns:
        List of normalized job dictionaries
    """
    return parse_and_normalize_positions(query_result_json)


@tool("find_people_at_company")
def find_people_at_company_tool(company: str, position: str) -> Dict[str, Any]:
    """
    Find relevant people at a company for a position.
    
    Args:
        company: Company name
        position: Position/role to search for
    
    Returns:
        Search results dictionary with organic_results
    """
    return search_profiles(
        company=company,
        position=position,
        output_file=None
    )


@tool("parse_profiles")
def parse_profiles_tool(query_result_json: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Parse profile search results into structured format.
    
    Args:
        query_result_json: Raw profile search results
    
    Returns:
        List of parsed profile dictionaries
    """
    return parse_profiles_from_json(query_result_json)


@tool("prioritize_profiles")
def prioritize_profiles_tool(profiles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Prioritize profiles by relevance (Hiring Manager > Team Lead > Director/VP).
    
    Args:
        profiles: List of profile dictionaries
    
    Returns:
        Prioritized list of profiles
    """
    return prioritize_relevant_people(profiles)


@tool("resolve_emails")
def resolve_emails_tool(
    profiles: List[Dict[str, Any]],
    company_name: str,
    search_online: bool = False
) -> List[Dict[str, Any]]:
    """
    Resolve email addresses for profiles.
    
    Args:
        profiles: List of profile dictionaries
        company_name: Company name for domain generation
        search_online: Whether to search online for emails
    
    Returns:
        List of profiles with email resolution information
    """
    return resolve_emails_for_profiles(profiles, company_name, search_online)


@tool("generate_outreach_email")
def generate_outreach_email_tool(
    email_info: Dict[str, Any],
    contact_info: Dict[str, Any],
    resume_data: Dict[str, Any],
    job_role: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Generate a personalized cold outreach email.
    
    Args:
        email_info: Dictionary with email_source, email_candidates, email_selected
        contact_info: Profile dictionary with name, company, role, etc.
        resume_data: Canonical resume dictionary
        job_role: Normalized job role dictionary
    
    Returns:
        Dictionary with email info, subject, and body
    """
    return llm_generate_email(email_info, contact_info, resume_data, job_role)

