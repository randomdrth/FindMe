import os
import json
import argparse
import logging
from typing import List, Dict, Any, Optional, Tuple, Union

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

# roles & rule patterns

CANONICAL_ROLES: List[str] = [
    "Data Scientist",
    "Machine Learning Engineer",
    "Software Engineer",
    "Data Engineer",
    "Analytics / BI Analyst",
    "Research / Applied Scientist",
    "Product Manager",
    "Quant / Trading",
    "DevOps / MLOps Engineer",
    "Security Engineer",
    "Other",
]

# simple substring rules for clear matches + 
# lowercased substrings → canonical role
RULE_KEYWORDS: Dict[str, List[str]] = {
    "Data Scientist": [
        "data scientist",
        "data science",
        "ml scientist",
        "ai scientist",
        "research data scientist",
    ],
    "Machine Learning Engineer": [
        "machine learning engineer",
        "ml engineer",
        "ai engineer",
        "applied scientist",
        "deep learning engineer",
    ],
    "Software Engineer": [
        "software engineer",
        "swe",
        "backend engineer",
        "front end engineer",
        "frontend engineer",
        "full stack engineer",
        "fullstack engineer",
    ],
    "Data Engineer": [
        "data engineer",
        "etl engineer",
        "analytics engineer",
    ],
    "Analytics / BI Analyst": [
        "data analyst",
        "business analyst",
        "bi analyst",
        "business intelligence",
        "analytics engineer",
        "analytics specialist",
    ],
    "Research / Applied Scientist": [
        "research scientist",
        "research engineer",
        "research associate",
        "ai researcher",
        "ml researcher",
    ],
    "Product Manager": [
        "product manager",
        "product management",
        "pm -",
        "product owner",
    ],
    "Quant / Trading": [
        "quantitative",
        "quant researcher",
        "quant research",
        "trader",
        "trading",
        "portfolio analyst",
    ],
    "DevOps / MLOps Engineer": [
        "devops",
        "site reliability engineer",
        "sre",
        "mlops",
        "platform engineer",
        "infrastructure engineer",
    ],
    "Security Engineer": [
        "security engineer",
        "application security",
        "appsec",
        "infosec",
        "security analyst",
    ],
}

# priority ordering if multiple rules fire
ROLE_PRIORITY: List[str] = [
    "Machine Learning Engineer",
    "Data Scientist",
    "Research / Applied Scientist",
    "Quant / Trading",
    "Software Engineer",
    "Data Engineer",
    "Analytics / BI Analyst",
    "DevOps / MLOps Engineer",
    "Security Engineer",
    "Product Manager",
]


# rule-based matcher

def rule_match_title(title: str) -> Tuple[Optional[str], float]:
    """
    Try to match a title using simple keyword rules.

    Returns (canonical_role, confidence).
    If no match, returns (None, 0.0).
    """
    t = title.lower()
    matched_roles = []

    for role, keywords in RULE_KEYWORDS.items():
        for kw in keywords:
            if kw in t:
                matched_roles.append(role)
                break  # no need to check more keywords for this role

    if not matched_roles:
        return None, 0.0

    # if there are multiple matches, pick the one with highest priority
    matched_roles = sorted(
        matched_roles,
        key=lambda r: ROLE_PRIORITY.index(r) if r in ROLE_PRIORITY else len(ROLE_PRIORITY),
    )
    chosen = matched_roles[0]
    confidence = 0.95  # heuristic; could be tuned

    return chosen, confidence


# llm-based role generator from full resume

def llm_generate_roles_from_resume(resume_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Use Claude to analyze the full resume (skills, education, experience) and suggest
    canonical roles the person could pursue based on their capabilities.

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

Suggest specific, realistic job roles (e.g., "Machine Learning Engineer", "Data Scientist", "Product Manager", "Business Intelligence Analyst", etc.). Rank them by how well their profile matches and how realistic the transition would be.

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

Analyze this person's full profile creatively and suggest roles they could pursue - think beyond their past titles.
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

def generate_roles(resume_data: Union[List[str], Dict[str, Any]]) -> Dict[str, Any]:
    """
    RoleGeneratorAgent that analyzes full resume to suggest roles based on capabilities.

    Accepts either:
    - A list of job titles: ["Data Scientist", "ML Engineer", ...] (legacy support)
    - A full resume JSON dict with skills, education, and experience (preferred)

    For resume JSON:
    1. Analyzes skills, education, and work experience descriptions
    2. Uses LLM to suggest canonical roles based on capabilities (not just past titles)
    3. Returns roles ranked by confidence with reasoning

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
    # Handle both list (legacy) and dict (preferred) formats
    if isinstance(resume_data, dict):
        # Full resume analysis - generate roles based on capabilities
        if not resume_data.get("skills") and not resume_data.get("experience") and not resume_data.get("education"):
            raise ValueError("Resume JSON must contain at least one of: 'skills', 'experience', or 'education'.")
        
        # Generate roles from full resume analysis
        mappings = llm_generate_roles_from_resume(resume_data)
        
    elif isinstance(resume_data, list):
        # Legacy mode: treat as list of titles (for backward compatibility)
        logging.warning("Using legacy title-based mode. For better results, pass full resume JSON.")
        extracted_titles = resume_data
        mappings: List[Dict[str, Any]] = []
        unresolved_titles: List[str] = []

        # Rule-based pass
        for title in extracted_titles:
            title_clean = title.strip()
            if not title_clean:
                continue

            role, conf = rule_match_title(title_clean)
            if role is None:
                unresolved_titles.append(title_clean)
            else:
                mappings.append(
                    {
                        "canonical_role": role,
                        "confidence": conf,
                        "source": "rule",
                        "reasoning": f"Matched title: {title_clean}",
                    }
                )

        # LLM-based pass for unresolved titles (if needed)
        if unresolved_titles:
            # For legacy mode, we'd need to keep the old llm_map_titles function
            # But since we're focusing on resume analysis, we'll just use rule-based
            for title in unresolved_titles:
                mappings.append(
                    {
                        "canonical_role": "Other",
                        "confidence": 0.5,
                        "source": "rule_fallback",
                        "reasoning": f"Could not match title: {title}",
                    }
                )
    else:
        raise TypeError("resume_data must be either a list of titles or a dict with resume data.")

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
        description="Generate canonical roles based on full resume analysis (skills, education, experience)."
    )
    parser.add_argument(
        "--titles",
        nargs="+",
        help="[Legacy] Job titles to classify. For better results, use --input_json with full resume.",
    )
    parser.add_argument(
        "--input_json",
        type=str,
        default=None,
        help="Path to full resume JSON file with skills, education, and experience.",
    )
    args = parser.parse_args()

    if args.titles:
        # Pass list of titles directly
        result = generate_roles(args.titles)
    elif args.input_json:
        # Load full JSON and pass it - function will extract extracted_titles
        with open(args.input_json, "r", encoding="utf-8") as f:
            resume_json = json.load(f)
        result = generate_roles(resume_json)
    else:
        raise SystemExit("Provide either --titles or --input_json.")

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

### Usage examples:
### python role_generator.py --input_json test_resume.json
### python role_generator.py --titles "Data Scientist" "ML Engineer"  # Legacy mode