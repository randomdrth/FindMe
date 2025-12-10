import os
import json
import argparse
import logging
from typing import List, Dict, Any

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

# llm-based role generator from full resume

def llm_generate_roles_from_resume(resume_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Use Claude to analyze the full resume (skills, education, experience) and suggest
    roles the person could pursue based on their capabilities.

    The LLM is not restricted to any predefined list of roles and can suggest any role
    that fits the person's profile, including niche or emerging roles.

    Returns a list of role suggestions:
    [
      {
        "canonical_role": "...",
        "confidence": float,
        "reasoning": "brief explanation"
      },
      ...
    ]
    """
    logging.info("Analyzing full resume to generate potential roles based on skills, education, and experience.")

    # Extract resume components
    skills = resume_data.get("skills", [])
    education = resume_data.get("education", [])
    experience = resume_data.get("experience", [])
    
    # Format experience for the prompt
    experience_text = ""
    for exp in experience:
        exp_text = f"- {exp.get('title', 'N/A')} at {exp.get('company', 'N/A')}"
        if exp.get('description'):
            exp_text += f": {exp['description']}"
        experience_text += exp_text + "\n"
    
    # Format education for the prompt
    education_text = ""
    for edu in education:
        edu_text = f"- {edu.get('degree', 'N/A')} from {edu.get('institution', 'N/A')}"
        education_text += edu_text + "\n"

    prompt = f"""
You are a creative career advisor analyzing a resume to suggest potential roles a person could pursue based on their skills, education, and experience - NOT just their past job titles.

Consider their:
- Technical skills and tools
- Educational background
- Work experience descriptions and accomplishments
- Overall profile and capabilities
- Transferable skills and potential growth areas

Think creatively and broadly about what roles this person could excel in. Don't limit yourself to their past job titles - think about what they COULD do based on their capabilities, skills, and potential. Consider roles they might not have held yet but would be well-suited for.

Suggest specific, realistic job roles that match their profile. You are NOT restricted to any predefined list of roles - suggest ANY role that fits their skills, experience, and potential, regardless of whether it's a common role or something more specialized. Examples might include roles like "Machine Learning Engineer", "Data Scientist", "Product Manager", "Business Intelligence Analyst", but feel free to suggest any role that fits - including niche roles, emerging roles, or roles from any industry or domain.

Rank suggestions by how well their profile matches and how realistic the transition would be.

Return ONLY valid JSON in the following format (a list, not an object):

[
  {{
    "canonical_role": "<specific job role title>",
    "confidence": 0.0-1.0,
    "reasoning": "<brief 1-2 sentence explanation of why this role fits based on their skills/experience/education>"
  }},
  ...
]

Resume Details:

Skills: {skills}

Education:
{education_text}

Experience:
{experience_text}

Analyze this person's full profile creatively and suggest roles they could pursue - think beyond their past titles and any predefined role lists.
"""

    resp = client.messages.create(
        model="claude-3-5-haiku-20241022",
        max_tokens=2048,
        system="Return ONLY a JSON array as specified. No extra commentary. Analyze the full resume, not just job titles.",
        messages=[{"role": "user", "content": prompt}],
    )

    raw = resp.content[0].text.strip()
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        logging.error("Failed to parse JSON from Claude in llm_generate_roles_from_resume.")
        logging.error(f"Raw response:\n{raw}")
        raise ValueError("Claude did not return valid JSON in llm_generate_roles_from_resume.") from e

    # basic validation - accept any role name the LLM suggests
    mappings: List[Dict[str, Any]] = []
    for item in data:
        role = item.get("canonical_role")
        conf = item.get("confidence", 0.7)
        reasoning = item.get("reasoning", "")

        # Accept any role name - don't restrict to canonical roles
        if not isinstance(role, str) or not role.strip():
            continue  # skip invalid role names

        try:
            conf_f = float(conf)
        except (TypeError, ValueError):
            conf_f = 0.7

        conf_f = max(0.0, min(1.0, conf_f))

        mappings.append(
            {
                "canonical_role": role.strip(),
                "confidence": conf_f,
                "reasoning": reasoning,
                "source": "llm_resume_analysis",
            }
        )

    return mappings


# main rolegenerator logic

def generate_roles(resume_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    RoleGeneratorAgent that analyzes full resume to suggest roles based on capabilities.

    Accepts a full resume JSON dict with skills, education, and experience.

    1. Analyzes skills, education, and work experience descriptions
    2. Uses LLM to suggest roles based on capabilities (not restricted to any predefined list)
    3. Returns roles ranked by confidence with reasoning

    Args:
        resume_data: Dictionary containing resume data with at least one of:
                    'skills', 'experience', or 'education'

    Returns:
       {
         "canonical_roles": [...],
         "mappings": [
           {
             "canonical_role": "...",
             "confidence": 0.0-1.0,
             "reasoning": "...",
             "source": "llm_resume_analysis"
           },
           ...
         ]
       }
    """
    if not isinstance(resume_data, dict):
        raise TypeError("resume_data must be a dict with resume data (skills, education, experience).")
    
    if not resume_data.get("skills") and not resume_data.get("experience") and not resume_data.get("education"):
        raise ValueError("Resume JSON must contain at least one of: 'skills', 'experience', or 'education'.")
    
    # Generate roles from full resume analysis
    mappings = llm_generate_roles_from_resume(resume_data)

    # Aggregate canonical roles (sort by confidence, then alphabetically)
    canonical_set = {
        m["canonical_role"]
        for m in mappings
    }
    canonical_roles_sorted = sorted(canonical_set)

    # Sort mappings by confidence (highest first)
    mappings_sorted = sorted(mappings, key=lambda x: x.get("confidence", 0.0), reverse=True)

    return {
        "canonical_roles": canonical_roles_sorted,
        "mappings": mappings_sorted,
    }


# CLI for quick testing

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate role suggestions based on full resume analysis (skills, education, experience)."
    )
    parser.add_argument(
        "--input_json",
        type=str,
        required=True,
        help="Path to full resume JSON file with skills, education, and experience.",
    )
    args = parser.parse_args()

    with open(args.input_json, "r", encoding="utf-8") as f:
        resume_json = json.load(f)
    result = generate_roles(resume_json)

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

### Usage example:
### python role_generator.py --input_json "./test_files/test_resume.json"