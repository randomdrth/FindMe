"""
CrewAI agents for the FindMe pipeline.

Each agent wraps existing business logic while providing CrewAI agent interface.
"""

import os
from typing import Dict, Any
from crewai import Agent
from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic

load_dotenv(".venv/.env")

# Get model configuration
CLAUDE_API_KEY = os.getenv("CLAUDE_API_KEY")
MODEL_NAME = "claude-3-5-haiku-20241022"

# Create Claude LLM instance for CrewAI agents
if not CLAUDE_API_KEY:
    raise RuntimeError("CLAUDE_API_KEY is not set in the environment or .env file.")

# Set ANTHROPIC_API_KEY for langchain-anthropic (it checks this env var)
os.environ["ANTHROPIC_API_KEY"] = CLAUDE_API_KEY

claude_llm = ChatAnthropic(
    model=MODEL_NAME,
    api_key=CLAUDE_API_KEY,
    temperature=0.7
)


def create_resume_parser_agent() -> Agent:
    """
    Create ResumeParserAgent - converts raw resume PDF to structured JSON.
    
    Role: Resume Parsing Agent
    Goal: Extract structured information from resume PDF
    """
    return Agent(
        role="Resume Parsing Agent",
        goal="Extract structured information (skills, experience, education, seniority) from resume PDF files and convert them to canonical JSON format",
        backstory="You are an expert resume parser with deep understanding of various resume formats. You excel at extracting key information including technical skills, work experience, educational background, and seniority levels from unstructured resume text.",
        verbose=True,
        allow_delegation=False,
        llm=claude_llm,
    )


def create_role_inference_agent() -> Agent:
    """
    Create RoleInferenceAgent - infers realistic job titles from resume.
    
    Role: Role Inference Agent
    Goal: Generate relevant job titles based on candidate profile
    """
    return Agent(
        role="Role Inference Agent",
        goal="Analyze resume data (skills, education, experience) to infer realistic, industry-aligned job titles that match the candidate's profile and seniority level",
        backstory="You are a career advisor and job market expert. You understand how skills, education, and experience translate to specific job roles. You think creatively about career paths and can identify roles candidates might not have held yet but are well-suited for based on their capabilities.",
        verbose=True,
        allow_delegation=False,
        llm=claude_llm,
    )


def create_job_search_agent() -> Agent:
    """
    Create JobSearchAgent - queries open positions using job titles.
    
    Role: Job Search Agent
    Goal: Query job positions from search APIs
    """
    return Agent(
        role="Job Search Agent",
        goal="Query job search APIs to find open positions matching inferred job titles, returning raw job listing data",
        backstory="You are a job search specialist with expertise in querying various job search platforms and APIs. You know how to construct effective search queries and retrieve relevant job postings.",
        verbose=True,
        allow_delegation=False,
        llm=claude_llm,
    )


def create_job_normalizer_agent() -> Agent:
    """
    Create JobNormalizerAgent - normalizes raw job listings into structured JSON.
    
    Role: Job Normalization Agent
    Goal: Normalize raw job listings into clean structured JSON
    """
    return Agent(
        role="Job Normalization Agent",
        goal="Parse and normalize raw job listings into structured JSON format with company_name, role_title, department, required_skills, seniority, and role_summary",
        backstory="You are a data normalization expert specializing in job market data. You excel at extracting and structuring information from unstructured job postings, identifying key details like required skills, seniority levels, and department information.",
        verbose=True,
        allow_delegation=False,
        llm=claude_llm,
    )


def create_people_finder_agent() -> Agent:
    """
    Create PeopleFinderAgent - finds relevant people at companies.
    
    Role: People Discovery Agent
    Goal: Find relevant contacts at target companies
    """
    return Agent(
        role="People Discovery Agent",
        goal="Find relevant people at target companies, prioritizing Hiring Managers, Team Leads, and Directors/VPs of Engineering/Data/Product departments",
        backstory="You are a professional networking specialist who excels at finding the right contacts at companies. You understand organizational hierarchies and know how to identify key decision-makers and hiring managers for specific roles.",
        verbose=True,
        allow_delegation=False,
        llm=claude_llm,
    )


def create_email_resolver_agent() -> Agent:
    """
    Create EmailResolverAgent - resolves emails or generates permutations.
    
    Role: Email Resolution Agent
    Goal: Resolve email addresses using multiple methods
    """
    return Agent(
        role="Email Resolution Agent",
        goal="Resolve email addresses for contacts using existing data, online search, or generating common email format permutations based on name and company domain",
        backstory="You are an email research specialist with expertise in finding contact information. You know common email formats used by companies and can generate likely email permutations when direct information isn't available.",
        verbose=True,
        allow_delegation=False,
        llm=claude_llm,
    )


def create_outreach_writer_agent() -> Agent:
    """
    Create OutreachWriterAgent - generates cold outreach emails.
    
    Role: Outreach Email Writer Agent
    Goal: Generate professional, personalized cold outreach emails
    """
    return Agent(
        role="Outreach Email Writer Agent",
        goal="Generate professional, concise, personalized cold outreach emails that mention the candidate's university, express interest in the specific role, and explain why the candidate is a good fit based on skills alignment",
        backstory="You are an expert business communication writer specializing in cold outreach. You write professional, respectful emails that are personalized and compelling without using hype language, emojis, or placeholders. You understand how to highlight relevant skills and experience effectively.",
        verbose=True,
        allow_delegation=False,
        llm=claude_llm,
    )

