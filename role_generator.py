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


# llm-based classifier

def llm_map_titles(titles: List[str]) -> List[Dict[str, Any]]:
    """
    Use Claude to map each title to a canonical role from CANONICAL_ROLES.

    Returns a list of mappings:
    [
      {
        "raw_title": "...",
        "canonical_role": "...",
        "confidence": float
      },
      ...
    ]
    """
    if not titles:
        return []

    logging.info(f"Sending {len(titles)} unresolved titles to Claude for mapping.")

    # exclude "Other" from the list Claude can pick; we can add it later if needed
    allowed_roles = [r for r in CANONICAL_ROLES if r != "Other"]

    prompt = f"""
You are a helpful assistant that maps noisy job titles to a small set of canonical roles.

Allowed canonical roles (choose exactly ONE of these, or "Other" if none fit):
{allowed_roles}

For each input title, choose the single best canonical role and a confidence between 0 and 1.

Return ONLY valid JSON in the following format (a list, not an object):

[
  {{
    "raw_title": "<original title>",
    "canonical_role": "<one of the allowed roles or 'Other'>",
    "confidence": 0.0-1.0
  }},
  ...
]

Input titles:
{titles}
"""

    resp = client.messages.create(
        model="claude-3-5-haiku-20241022",
        max_tokens=1024,
        system="Return ONLY a JSON array as specified. No extra commentary.",
        messages=[{"role": "user", "content": prompt}],
    )

    raw = resp.content[0].text.strip()
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        logging.error("Failed to parse JSON from Claude in llm_map_titles.")
        logging.error(f"Raw response:\n{raw}")
        raise ValueError("Claude did not return valid JSON in llm_map_titles.") from e

    # basic validation
    mappings: List[Dict[str, Any]] = []
    for item in data:
        raw_title = item.get("raw_title")
        role = item.get("canonical_role")
        conf = item.get("confidence", 0.7)

        if not isinstance(raw_title, str):
            continue

        if role not in CANONICAL_ROLES:
            if role in allowed_roles:
                pass  # fine
            elif role == "Other":
                role = "Other"
            else:
                # if unknown role; fall back to Other
                role = "Other"

        try:
            conf_f = float(conf)
        except (TypeError, ValueError):
            conf_f = 0.7

        conf_f = max(0.0, min(1.0, conf_f))

        mappings.append(
            {
                "raw_title": raw_title,
                "canonical_role": role,
                "confidence": conf_f,
            }
        )

    return mappings


# main rolegenerator logic

def generate_roles(resume_data: Union[List[str], Dict[str, Any]]) -> Dict[str, Any]:
    """
    Hybrid RoleGeneratorAgent.

    Accepts either:
    - A list of job titles: ["Data Scientist", "ML Engineer", ...]
    - A full resume JSON dict with 'extracted_titles' key (like test_resume.json)

    1. Apply rule-based mapping to all titles.
    2. For any titles not matched, send them to the LLM.
    3. Merge results; produce:
       {
         "canonical_roles": [...],
         "mappings": [...]
       }
    """
    # Extract titles from input - handle both list and dict formats
    if isinstance(resume_data, dict):
        extracted_titles = resume_data.get("extracted_titles", [])
        if not extracted_titles:
            raise ValueError("Resume JSON must contain 'extracted_titles' key with a list of job titles.")
    elif isinstance(resume_data, list):
        extracted_titles = resume_data
    else:
        raise TypeError("resume_data must be either a list of titles or a dict with 'extracted_titles' key.")

    mappings: List[Dict[str, Any]] = []
    unresolved_titles: List[str] = []

    # 1. rule-based pass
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
                    "raw_title": title_clean,
                    "canonical_role": role,
                    "source": "rule",
                    "confidence": conf,
                }
            )

    # 2. llm-based pass for unresolved
    if unresolved_titles:
        llm_results = llm_map_titles(unresolved_titles)
        for item in llm_results:
            mappings.append(
                {
                    "raw_title": item["raw_title"],
                    "canonical_role": item["canonical_role"],
                    "source": "llm",
                    "confidence": item["confidence"],
                }
            )

    # 3. fill in any titles we somehow missed (shouldn't happen, but safety)
    seen_raw = {m["raw_title"] for m in mappings}
    for title in extracted_titles:
        t = title.strip()
        if t and t not in seen_raw:
            mappings.append(
                {
                    "raw_title": t,
                    "canonical_role": "Other",
                    "source": "unknown",
                    "confidence": 0.0,
                }
            )

    # 4. aggregate canonical roles (exclude "Other")
    canonical_set = {
        m["canonical_role"]
        for m in mappings
        if m["canonical_role"] != "Other"
    }
    canonical_roles_sorted = sorted(canonical_set)

    return {
        "canonical_roles": canonical_roles_sorted,
        "mappings": mappings,
    }


# CLI for quick testing

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate canonical roles from extracted job titles."
    )
    parser.add_argument(
        "--titles",
        nargs="+",
        help="Job titles to classify. Example: --titles 'Data Science Intern' 'Applied Scientist II'",
    )
    parser.add_argument(
        "--input_json",
        type=str,
        default=None,
        help="Path to JSON file (full resume JSON or JSON with 'extracted_titles' key).",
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
### python role_generator.py --titles "Data Scientist" "ML Engineer"
### python role_generator.py --input_json test_resume.json