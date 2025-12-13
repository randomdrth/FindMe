import os
import json
import argparse
import logging
from typing import Dict, Any

from dotenv import load_dotenv
from anthropic import Anthropic

# setup
load_dotenv(".venv/.env")

logging.basicConfig(
    level=logging.INFO,
    format="[%(levelname)s] %(message)s",
)

CLAUDE_API_KEY = os.getenv("CLAUDE_API_KEY")
if not CLAUDE_API_KEY:
    raise RuntimeError("CLAUDE_API_KEY is not set in the environment or .env file.")

client = Anthropic(api_key=CLAUDE_API_KEY)


def llm_generate_email(
    email_info: Dict[str, Any],
    contact_info: Dict[str, Any],
    resume_data: Dict[str, Any],
    job_role: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Generate a personalized, professional cold outreach email.

    Uses information from:
    - Email info: email candidates and selected email
    - Contact info: name, company, role, snippet
    - Resume data: skills, experience, education
    - Job role: normalized job listing with role_title, company_name, required_skills, etc.

    Email Requirements:
    - Must mention candidate university
    - Must express interest in the specific role
    - Must explain why candidate is a good fit (skills alignment)
    - Professional, concise, and personalized
    - No hype language, no emojis, no placeholders

    Args:
        email_info: Dictionary with email_source, email_candidates, email_selected
        contact_info: Dictionary with name, company, role, link, snippet
        resume_data: Dictionary with skills, experience, education
        job_role: Dictionary with company_name, role_title, required_skills, seniority, role_summary

    Returns:
        Dictionary containing all email_info fields plus subject and body
    """
    logging.info(f"Generating personalized email for {contact_info.get('name', 'contact')}")

    # Extract contact information
    contact_name = contact_info.get("name", "")
    contact_company = contact_info.get("company", "")
    contact_role = contact_info.get("role", "")
    contact_snippet = contact_info.get("snippet", "")

    # Extract job role information (with defaults for missing fields)
    job_title = job_role.get("role_title", "") or ""
    job_company = job_role.get("company_name", "") or ""
    job_skills = job_role.get("required_skills", []) or []
    job_summary = job_role.get("role_summary", "") or ""
    job_department = job_role.get("department", "") or ""

    # Format resume information
    skills = resume_data.get("skills", [])
    experience = resume_data.get("experience", [])
    education = resume_data.get("education", [])
    
    # Extract university name from education
    university = ""
    for edu in education:
        institution = edu.get("institution", "")
        if institution:
            university = institution
            break

    # Format experience for context
    experience_text = ""
    for exp in experience:
        exp_text = f"- {exp.get('title', 'N/A')} at {exp.get('company', 'N/A')}"
        if exp.get('description'):
            exp_text += f": {exp['description']}"
        experience_text += exp_text + "\n"

    # Format education for context
    education_text = ""
    for edu in education:
        edu_text = f"- {edu.get('degree', 'N/A')} from {edu.get('institution', 'N/A')}"
        education_text += edu_text + "\n"

    # Find skills alignment
    matching_skills = []
    if skills and job_skills:
        skills_lower = [s.lower() for s in skills]
        job_skills_lower = [s.lower() for s in job_skills]
        matching_skills = [s for s in skills_lower if any(js in s or s in js for js in job_skills_lower)]
    
    prompt = f"""
You are writing a professional, concise cold outreach email to express interest in a specific job role. This is a business email - keep it professional, respectful, and focused.

CONTACT PERSON INFORMATION:
- Name: {contact_name}
- Company: {contact_company}
- Role: {contact_role}
- About them: {contact_snippet}

JOB ROLE INFORMATION:
- Role Title: {job_title}
- Company: {job_company}
- Department: {job_department if job_department else 'Not specified'}
- Required Skills: {', '.join(job_skills) if job_skills else 'Not specified'}
- Role Summary: {job_summary if job_summary else 'Not specified'}

YOUR BACKGROUND (from resume):
- University: {university if university else 'Not specified'}
- Skills: {', '.join(skills) if skills else 'Not specified'}
- Matching Skills: {', '.join(matching_skills) if matching_skills else 'None explicitly matching'}

Experience:
{experience_text if experience_text else 'Not specified'}

Education:
{education_text if education_text else 'Not specified'}

EMAIL REQUIREMENTS (STRICT):

1. **MUST MENTION**: 
   - Your university ({university if university else 'your educational background'})
   - Your interest in the specific role ({job_title} at {job_company})
   - Why you are a good fit (skills alignment: {', '.join(matching_skills[:3]) if matching_skills else 'relevant skills and experience'})

2. **Professional Tone**: Business email - respectful, polished, not casual. No hype language, no emojis, no placeholders.

3. **Structure** (keep it concise - 2-3 short paragraphs, ~120-150 words):
   - **Opening**: Use their name. Briefly introduce yourself and mention your university.
   - **Body**: Express specific interest in the {job_title} role at {job_company}. Explain why you're a good fit by highlighting relevant skills and experience that align with the role requirements.
   - **Closing**: Professional closing with a clear, low-pressure call to action (e.g., request for informational conversation or application guidance).

4. **Subject Line**: Specific and professional. Mention the role or your interest. Avoid generic phrases.

5. **CRITICAL CONSTRAINTS**:
   - NO hype language (avoid words like "amazing", "incredible", "game-changing")
   - NO emojis
   - NO placeholders (use actual information provided)
   - NO made-up information
   - DO mention university explicitly
   - DO express interest in the specific role
   - DO explain skills alignment
   - DO be professional and concise

Return ONLY valid JSON:

{{
  "subject": "<email subject line>",
  "body": "<email body text - use \\n for line breaks>"
}}
"""

    resp = client.messages.create(
        model="claude-3-5-haiku-20241022",
        max_tokens=1024,
        system="Return ONLY valid JSON as specified. No extra commentary. Write a compelling, personalized email.",
        messages=[{"role": "user", "content": prompt}],
    )

    raw = resp.content[0].text.strip()
    try:
        email_content = json.loads(raw)
    except json.JSONDecodeError as e:
        logging.error("Failed to parse JSON from Claude in llm_generate_email.")
        logging.error(f"Raw response:\n{raw}")
        raise ValueError("Claude did not return valid JSON in llm_generate_email.") from e

    # Validate required fields
    subject = email_content.get("subject", "").strip()
    body = email_content.get("body", "").strip()

    if not subject or not body:
        raise ValueError("Generated email missing subject or body.")

    # Combine email info with generated content
    result = {
        **email_info,  # Include all fields from email_info (email_source, email_candidates, email_selected)
        "subject": subject,
        "body": body,
    }

    return result


def generate_email_from_files(
    email_info_file: str,
    contact_info_file: str,
    resume_file: str,
    job_role_file: str,
) -> Dict[str, Any]:
    """
    Generate email from JSON files.

    Args:
        email_info_file: Path to JSON file with email information
        contact_info_file: Path to JSON file with contact information (or single contact object)
        resume_file: Path to JSON file with resume data
        job_role_file: Path to JSON file with normalized job role data

    Returns:
        Dictionary with email info, subject, and body
    """
    # Load email info
    with open(email_info_file, "r", encoding="utf-8") as f:
        email_info = json.load(f)

    # Load contact info (could be a list or single object)
    with open(contact_info_file, "r", encoding="utf-8") as f:
        contact_data = json.load(f)
    
    # Handle both list and single object formats
    if isinstance(contact_data, list):
        if not contact_data:
            raise ValueError("Contact info list is empty.")
        contact_info = contact_data[0]  # Use first contact if list
        logging.info(f"Using first contact from list: {contact_info.get('name', 'Unknown')}")
    elif isinstance(contact_data, dict):
        contact_info = contact_data
    else:
        raise TypeError("Contact info must be a dict or list of dicts.")

    # Load resume data
    with open(resume_file, "r", encoding="utf-8") as f:
        resume_data = json.load(f)
    
    # Load job role data
    with open(job_role_file, "r", encoding="utf-8") as f:
        job_role_data = json.load(f)
    
    # Handle both list and single object formats for job role
    if isinstance(job_role_data, list):
        if not job_role_data:
            raise ValueError("Job role list is empty.")
        job_role = job_role_data[0]  # Use first job role if list
        logging.info(f"Using first job role from list: {job_role.get('role_title', 'Unknown')}")
    elif isinstance(job_role_data, dict):
        job_role = job_role_data
    else:
        raise TypeError("Job role must be a dict or list of dicts.")

    return llm_generate_email(email_info, contact_info, resume_data, job_role)


# CLI for quick testing

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate personalized emails using psychological principles."
    )
    parser.add_argument(
        "--email_info",
        type=str,
        required=True,
        help="Path to JSON file with email information (email_source, email_candidates, email_selected).",
    )
    parser.add_argument(
        "--contact_info",
        type=str,
        required=True,
        help="Path to JSON file with contact information (name, company, role, snippet). Can be a single object or list.",
    )
    parser.add_argument(
        "--resume",
        type=str,
        required=True,
        help="Path to JSON file with resume data (skills, experience, education).",
    )
    parser.add_argument(
        "--job_role",
        type=str,
        required=True,
        help="Path to JSON file with normalized job role data (company_name, role_title, required_skills, etc.).",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Optional path to save output JSON. If not provided, prints to stdout.",
    )
    args = parser.parse_args()

    result = generate_email_from_files(
        args.email_info,
        args.contact_info,
        args.resume,
        args.job_role,
    )

    output = json.dumps(result, indent=2)

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(output)
        logging.info(f"Generated email saved to {args.output}")
    else:
        print(output)


if __name__ == "__main__":
    main()

### Usage example:
### python email_generator.py --email_info test_files/input_email.json --contact_info test_files/parsed_profiles.json --resume test_files/test_resume.json
### python email_generator.py --email_info test_files/input_email.json --contact_info test_files/parsed_profiles.json --resume ./test_files/test_resume.json --output test_files/generated_email.json

