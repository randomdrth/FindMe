import os
import json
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


def llm_generate_linkedin_message(
    contact_info: Dict[str, Any],
    resume_data: Dict[str, Any],
    job_role: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Generate a professional and intriguing LinkedIn connection request or message.

    Uses information from:
    - Contact info: name, company, role, snippet, LinkedIn profile URL
    - Resume data: skills, experience, education
    - Job role: normalized job listing with role_title, company_name, required_skills, etc.

    LinkedIn Message Requirements:
    - Professional but more conversational than email
    - CRITICAL: Connection request note MUST be under 200 characters (including spaces)
    - CRITICAL: Full message MUST be under 200 characters (including spaces)
    - Must mention candidate university
    - Must express interest in the specific role
    - Must explain why candidate is a good fit (skills alignment)
    - Engaging and intriguing to encourage response
    - No hype language, no emojis, no placeholders
    - Be concise and direct - LinkedIn has strict character limits

    Args:
        contact_info: Dictionary with name, company, role, link, snippet
        resume_data: Dictionary with skills, experience, education
        job_role: Dictionary with company_name, role_title, required_skills, seniority, role_summary

    Returns:
        Dictionary containing:
        - message: Full LinkedIn message (for direct messages)
        - connection_request_note: Shorter note for connection requests
    """
    logging.info(f"Generating LinkedIn message for {contact_info.get('name', 'contact')}")

    # Extract contact information
    contact_name = contact_info.get("name", "")
    contact_company = contact_info.get("company", "")
    contact_role = contact_info.get("role", "")
    contact_snippet = contact_info.get("snippet", "")

    # Extract job role information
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
    for exp in experience[:3]:  # Limit to top 3 experiences
        exp_text = f"- {exp.get('title', 'N/A')} at {exp.get('company', 'N/A')}"
        if exp.get('description'):
            exp_text += f": {exp['description'][:100]}"
        experience_text += exp_text + "\n"

    # Find skills alignment
    matching_skills = []
    if skills and job_skills:
        skills_lower = [s.lower() for s in skills]
        job_skills_lower = [s.lower() for s in job_skills]
        matching_skills = [s for s in skills_lower if any(js in s or s in js for js in job_skills_lower)]

    prompt = f"""
You are writing a professional LinkedIn message or connection request to express interest in a specific job role. LinkedIn messages should be engaging, professional, and more conversational than formal emails.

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
- Skills: {', '.join(skills[:10]) if skills else 'Not specified'}
- Matching Skills: {', '.join(matching_skills[:5]) if matching_skills else 'None explicitly matching'}

Experience:
{experience_text if experience_text else 'Not specified'}

LINKEDIN MESSAGE REQUIREMENTS (STRICT):

1. **MUST INCLUDE**:
   - Your university ({university if university else 'your educational background'})
   - Your interest in the specific role ({job_title} at {job_company})
   - Why you are a good fit (skills alignment: {', '.join(matching_skills[:3]) if matching_skills else 'relevant skills and experience'})

2. **Tone**: Professional but conversational - LinkedIn is more casual than email. Be engaging and intriguing to encourage a response.

3. **Structure** (CRITICAL - Character Limits):
   - **Connection Request Note** (MUST be under 200 characters TOTAL, including spaces): Brief, engaging introduction. Use their name. Mention university, interest in role, and one key skill match. Be extremely concise - prioritize essential information only.
   - **Full Message** (MUST be under 200 characters TOTAL, including spaces): Concise message for direct messages. Mention university, interest in role, and key skill match. Be extremely concise and direct - every word counts.
   
   Example format (under 200 chars):
   "Hi [Name], I'm a [University] student interested in the [Role] at [Company]. My experience with [Skill] aligns well. Would love to connect!"

4. **CRITICAL CONSTRAINTS**:
   - NO hype language (avoid words like "amazing", "incredible", "game-changing")
   - NO emojis
   - NO placeholders (use actual information provided)
   - NO made-up information
   - DO mention university explicitly
   - DO express interest in the specific role
   - DO explain skills alignment
   - DO be professional, engaging, and intriguing
   - DO keep it concise (LinkedIn messages MUST be under 200 characters total)
   - CRITICAL: Count characters carefully - both connection_request_note and message must be under 200 characters

Return ONLY valid JSON:

{{
  "connection_request_note": "<brief note for connection request - MUST be under 200 characters>",
  "message": "<full LinkedIn message - MUST be under 200 characters, use \\n for line breaks>"
}}
"""

    resp = client.messages.create(
        model="claude-3-5-haiku-20241022",
        max_tokens=512,  # Reduced to encourage concise messages under 200 chars
        system="Return ONLY valid JSON as specified. No extra commentary. Write a compelling, professional LinkedIn message that is engaging and intriguing. CRITICAL: Both connection_request_note and message MUST be under 200 characters total (including spaces). Be extremely concise.",
        messages=[{"role": "user", "content": prompt}],
    )

    raw = resp.content[0].text.strip()
    try:
        linkedin_content = json.loads(raw)
    except json.JSONDecodeError as e:
        logging.error("Failed to parse JSON from Claude in llm_generate_linkedin_message.")
        logging.error(f"Raw response:\n{raw}")
        raise ValueError("Claude did not return valid JSON in llm_generate_linkedin_message.") from e

    # Validate required fields
    connection_note = linkedin_content.get("connection_request_note", "").strip()
    message = linkedin_content.get("message", "").strip()

    if not connection_note or not message:
        raise ValueError("Generated LinkedIn message missing connection_request_note or message.")
    
    # Enforce 200 character limit for LinkedIn
    if len(connection_note) > 200:
        logging.warning(f"Connection note is {len(connection_note)} characters, truncating to 200")
        connection_note = connection_note[:197] + "..."
    
    if len(message) > 200:
        logging.warning(f"Message is {len(message)} characters, truncating to 200")
        message = message[:197] + "..."

    result = {
        "connection_request_note": connection_note,
        "message": message,
    }
    
    logging.info(f"LinkedIn message lengths - Connection note: {len(connection_note)} chars, Message: {len(message)} chars")

    return result

