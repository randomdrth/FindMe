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
) -> Dict[str, Any]:
    """
    Generate a personalized, persuasive email using psychological principles.

    Uses information from:
    - Email info: email candidates and selected email
    - Contact info: name, company, role, snippet
    - Resume data: skills, experience, education

    Applies psychological principles:
    - Name hooking (personalization)
    - Relatability (finding common ground)
    - Conciseness and engagement
    - Indirect persuasion
    - Professional yet personable tone

    Args:
        email_info: Dictionary with email_source, email_candidates, email_selected
        contact_info: Dictionary with name, company, role, link, snippet
        resume_data: Dictionary with skills, experience, education

    Returns:
        Dictionary containing all email_info fields plus subject and body
    """
    logging.info(f"Generating personalized email for {contact_info.get('name', 'contact')}")

    # Extract contact information
    contact_name = contact_info.get("name", "")
    contact_company = contact_info.get("company", "")
    contact_role = contact_info.get("role", "")
    contact_snippet = contact_info.get("snippet", "")

    # Format resume information
    skills = resume_data.get("skills", [])
    experience = resume_data.get("experience", [])
    education = resume_data.get("education", [])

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

    prompt = f"""
You are writing a professional, concise email to connect with someone who is either at your level or in a higher position. Keep it professional, respectful, and value-focused.

CONTACT PERSON INFORMATION:
- Name: {contact_name}
- Company: {contact_company}
- Role: {contact_role}
- About them: {contact_snippet}

YOUR BACKGROUND (from resume):
Skills: {', '.join(skills) if skills else 'Not specified'}

Experience:
{experience_text if experience_text else 'Not specified'}

Education:
{education_text if education_text else 'Not specified'}

EMAIL REQUIREMENTS:

1. **Professional Tone**: This is a business email, not casual. Respectful and polished, but not overly formal or corporate-speak.

2. **Hierarchy Awareness**: The recipient may be at your level or senior. Adjust tone accordingly - show respect if they're senior, peer-level collegiality if equal.

3. **Structure** (keep it concise - 2-3 short paragraphs, ~100 words):
   - **Opening**: Use their name. Reference something specific from their profile/snippet to show you did research.
   - **Body**: Briefly introduce yourself with relevant background. Find a genuine connection point (shared interests, similar work, mutual value). Clearly articulate what value you could bring to a conversation.
   - **Call to Action**: End with a specific, low-pressure ask: suggest a brief video call or connection to discuss [specific topic related to their work/interests]. Make it clear what they might gain from the conversation.

4. **Subject Line**: Specific and personalized. Mention their name, company, or something from their profile. Avoid generic phrases.

5. **Key Principles**:
   - Name hook for personalization
   - Show genuine interest in them (not just what you want)
   - Demonstrate mutual value - what they could gain from connecting
   - Professional but personable
   - Concise - busy professionals appreciate brevity

IMPORTANT:
- Do NOT sound like spam, sales, or a template
- Do NOT make up information - only use what's provided
- Do NOT be overly casual or storytelling-focused
- DO be professional and respectful
- DO include a clear call to action (video call, connect, etc.)
- DO show what value they could gain from the conversation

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
) -> Dict[str, Any]:
    """
    Generate email from JSON files.

    Args:
        email_info_file: Path to JSON file with email information
        contact_info_file: Path to JSON file with contact information (or single contact object)
        resume_file: Path to JSON file with resume data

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

    return llm_generate_email(email_info, contact_info, resume_data)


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

