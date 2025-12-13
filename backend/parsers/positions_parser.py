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


def llm_parse_positions(organic_results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Use Claude to parse organic search results and extract structured position information.

    For each organic result, extracts:
    - title: The position/job title
    - company: The company name
    - location: The location (city, state, country, etc.)
    - year: The year (e.g., 2026)
    - level: The level (e.g., Internship, Senior, Entry-level, etc.)

    Only extracts information that can be reasonably inferred from the provided data.
    Leaves fields empty if information is not available.

    Args:
        organic_results: List of organic search result objects, each containing:
                        title, snippet, link, displayed_link, date, and other metadata

    Returns:
        List of position dictionaries, one per organic result
    """
    logging.info(f"Parsing {len(organic_results)} organic results to extract position information.")

    # Format organic results for the prompt
    results_text = ""
    for idx, result in enumerate(organic_results, 1):
        title = result.get("title", "")
        snippet = result.get("snippet", "")
        displayed_link = result.get("displayed_link", "")
        date = result.get("date", "")
        
        results_text += f"\n--- Result {idx} ---\n"
        results_text += f"Title: {title}\n"
        if snippet:
            results_text += f"Snippet: {snippet}\n"
        if displayed_link:
            results_text += f"Displayed Link: {displayed_link}\n"
        if date:
            results_text += f"Date: {date}\n"

    prompt = f"""
You are parsing search results to extract structured position/job information. For each search result provided below, extract the following information if it can be reasonably inferred from the data:

1. title: A generic, normalized position title - extract only the core role/field (e.g., "Data Science Intern", "Analytics", "Data Science", "Software Engineer"). Do NOT include location, year, company name, or program details. Examples:
   - "Data Science Intern - Summer 2026 | Visa" → "Data Science Intern"
   - "2026 US Summer Internships - Analytics & Data Science" → "Analytics & Data Science" or "Data Science"
   - "Data Scientist - Internship [Summer 2026] - New York" → "Data Scientist"
   - Extract just the core position type/field, not the full job posting title
2. company: The actual hiring company name (extract from snippet, title, or displayed_link)
   - CRITICAL: This is REQUIRED - you MUST extract a company name if at all possible
   - IMPORTANT: LinkedIn, Indeed, Glassdoor, etc. are job hosting platforms where jobs are posted, NOT the hiring company
   - If the link is from LinkedIn/Indeed/etc., the job posting is FOR another company (e.g., Amazon, Google, Microsoft)
   - Extract the actual hiring company from the snippet or title content, not from the URL domain
   - Look VERY CAREFULLY in the snippet and title - company names are almost always mentioned
   - Common patterns: "at [Company]", "for [Company]", "[Company] is hiring", "[Company] - [Role]", "[Role] @ [Company]", "Join [Company]"
   - Company names are capitalized proper nouns (Amazon, Google, Microsoft, Meta, Apple, Netflix, Tesla, etc.)
   - Example: LinkedIn link with snippet "Machine Learning Engineer at Amazon" → company is "Amazon", not "LinkedIn"
   - Example: Title "Data Scientist - Google" → company is "Google"
   - Example: Snippet "Join our team at Microsoft..." → company is "Microsoft"
   - Only leave company empty if you absolutely cannot find ANY company name after careful examination
3. location: The location where the position is located (city, state, country, etc.) - leave empty if not specified
4. year: The year associated with the position (e.g., 2026, 2025) - leave empty if not specified
5. level: The level of the position (e.g., "Internship", "Senior", "Entry-level", "Junior", "Mid-level", etc.) - leave empty if not specified

Important guidelines:
- Only extract information that is clearly present or can be reasonably inferred from the provided data
- If information is not available or unclear, leave that field as an empty string ""
- Do NOT make up or guess information that isn't present
- For title: Extract a generic, normalized position title - just the core role/field. Remove location, year, company, program names, and other metadata from the title field
- Company name: Extract the ACTUAL hiring company from the content (snippet/title), not from the URL domain
- Company name can often be found in the displayed_link (e.g., "careers.twosigma.com" suggests "Two Sigma")
- If displayed_link contains "linkedin.com" or "indeed.com", these are hosting platforms - extract the company from the snippet/title content instead
- Look for company names mentioned in phrases like "at [Company]", "for [Company]", "[Company] is hiring", etc.
- Location may be in the title (e.g., "- New York") or snippet
- Year may be in the title (e.g., "Summer 2026") or date field
- Level may be in the title (e.g., "Internship", "Senior Data Scientist") or snippet
- If a field cannot be determined, use an empty string - never invent information

Return ONLY valid JSON in the following format (a JSON array, not an object):

[
  {{
    "title": "<position title or empty string>",
    "company": "<company name or empty string>",
    "location": "<location or empty string>",
    "year": "<year or empty string>",
    "level": "<level or empty string>"
  }},
  ...
]

Return one object per search result, in the same order as provided.

Search Results:
{results_text}
"""

    resp = client.messages.create(
        model="claude-3-5-haiku-20241022",
        max_tokens=2048,
        system="Return ONLY a JSON array as specified. No extra commentary. Extract only information that is clearly present in the data. Never make up or invent information - use empty strings for missing fields.",
        messages=[{"role": "user", "content": prompt}],
    )

    raw = resp.content[0].text.strip()
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        logging.error("Failed to parse JSON from Claude in llm_parse_positions.")
        logging.error(f"Raw response:\n{raw}")
        raise ValueError("Claude did not return valid JSON in llm_parse_positions.") from e

    # Validate and clean the results
    positions: List[Dict[str, Any]] = []
    for idx, item in enumerate(data):
        position = {
            "title": item.get("title", "").strip() if isinstance(item.get("title"), str) else "",
            "company": item.get("company", "").strip() if isinstance(item.get("company"), str) else "",
            "location": item.get("location", "").strip() if isinstance(item.get("location"), str) else "",
            "year": item.get("year", "").strip() if isinstance(item.get("year"), str) else "",
            "level": item.get("level", "").strip() if isinstance(item.get("level"), str) else "",
        }
        positions.append(position)

    # Ensure we have the same number of positions as organic results
    if len(positions) != len(organic_results):
        logging.warning(
            f"Number of parsed positions ({len(positions)}) doesn't match "
            f"number of organic results ({len(organic_results)}). "
            f"Some results may have been skipped."
        )

    return positions


def parse_positions_from_json(query_result_json: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Parse positions from a query result JSON file.

    Extracts organic_results and uses LLM to parse position information.

    Args:
        query_result_json: Dictionary containing search query results with an
                          "organic_results" key containing a list of result objects

    Returns:
        List of position dictionaries, one per organic result
    """
    if not isinstance(query_result_json, dict):
        raise TypeError("query_result_json must be a dictionary.")

    organic_results = query_result_json.get("organic_results", [])
    if not organic_results:
        logging.warning("No organic_results found in the JSON. Returning empty list.")
        return []

    if not isinstance(organic_results, list):
        raise TypeError("organic_results must be a list.")

    return llm_parse_positions(organic_results)


def normalize_job_listings(parsed_positions: List[Dict[str, Any]], organic_results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Normalize parsed positions into structured job listings with required fields.
    
    Takes parsed positions and original organic results to extract additional information
    like required_skills, department, and role_summary using LLM.
    
    Args:
        parsed_positions: List of parsed position dictionaries with title, company, location, year, level
        organic_results: Original organic search results with full snippet and link information
    
    Returns:
        List of normalized job dictionaries with:
        - company_name
        - role_title
        - department (if inferable)
        - required_skills
        - seniority
        - role_summary
    """
    logging.info(f"Normalizing {len(parsed_positions)} positions into structured job listings.")
    
    # Combine parsed positions with original organic results for richer context
    combined_data = []
    for idx, pos in enumerate(parsed_positions):
        original_result = organic_results[idx] if idx < len(organic_results) else {}
        combined_data.append({
            "parsed": pos,
            "original": {
                "title": original_result.get("title", ""),
                "snippet": original_result.get("snippet", ""),
                "link": original_result.get("link", ""),
            }
        })
    
    # Format for LLM prompt
    jobs_text = ""
    for idx, item in enumerate(combined_data, 1):
        parsed = item["parsed"]
        original = item["original"]
        jobs_text += f"\n--- Job {idx} ---\n"
        jobs_text += f"Title: {original.get('title', '')}\n"
        jobs_text += f"Company: {parsed.get('company', '')}\n"
        jobs_text += f"Location: {parsed.get('location', '')}\n"
        jobs_text += f"Level: {parsed.get('level', '')}\n"
        jobs_text += f"Snippet: {original.get('snippet', '')}\n"
        jobs_text += f"Link: {original.get('link', '')}\n"
    
    prompt = f"""
You are normalizing job listings into a structured format. For each job provided below, extract and structure the following information:

1. company_name: The actual hiring company name (normalized, consistent format)
   - CRITICAL: This is the MOST IMPORTANT field - you MUST extract a company name if at all possible
   - IMPORTANT: LinkedIn, Indeed, Glassdoor, etc. are job hosting platforms where jobs are posted, NOT the hiring company
   - If the link is from LinkedIn/Indeed/etc., the job posting is FOR another company (e.g., Amazon, Google, Microsoft)
   - Extract the actual hiring company from the snippet or title content, not from the URL domain
   - Look carefully in the snippet and title for company names - they are almost always mentioned
   - Common patterns: "at [Company]", "for [Company]", "[Company] is hiring", "[Company] - [Role]", "[Role] @ [Company]"
   - Company names are often capitalized proper nouns (e.g., "Amazon", "Google", "Microsoft", "Meta", "Apple")
   - If the snippet mentions multiple companies, use the one that is hiring for this specific role
   - Only leave company_name empty if you absolutely cannot find any company name in the snippet or title
   - Example: A LinkedIn link with snippet "Machine Learning Engineer at Amazon" → company_name is "Amazon", not "LinkedIn"
   - Example: Title "Data Scientist - Google" → company_name is "Google"
   - Example: Snippet "Join our team at Microsoft..." → company_name is "Microsoft"
2. role_title: The job title/role (normalized, consistent format)
3. department: The department or team (e.g., "Engineering", "Data Science", "Product", "Analytics") - leave empty if not inferable
4. required_skills: List of key skills/technologies mentioned (extract from snippet/title) - return as JSON array of strings
5. seniority: The seniority level (e.g., "Intern", "Entry-level", "Mid-level", "Senior", "Lead", "Principal") - normalize from level field or infer from title
6. role_summary: A brief 1-2 sentence summary of the role based on the snippet and title - leave empty if insufficient information

Important guidelines:
- Only extract information that is clearly present or can be reasonably inferred
- If information is not available, use empty string "" or empty array []
- Do NOT make up information
- company_name: Extract the ACTUAL hiring company from the content (snippet/title), not from the URL domain
- If link contains "linkedin.com" or "indeed.com", these are hosting platforms - extract the company from the snippet/title content instead
- Look for company names mentioned in phrases like "at [Company]", "for [Company]", "[Company] is hiring", etc.
- Normalize company names (remove extra spaces, standardize format)
- Normalize role titles (consistent capitalization, remove extra details)
- For required_skills: Extract only skills/technologies explicitly mentioned or strongly implied
- For seniority: Map common variations (e.g., "Internship" → "Intern", "Entry-level" → "Entry-level")
- For role_summary: Create a concise summary based on available information

Return ONLY valid JSON in the following format (a JSON array, not an object):

[
  {{
    "company_name": "<company name or empty string>",
    "role_title": "<job title or empty string>",
    "department": "<department or empty string>",
    "required_skills": ["<skill1>", "<skill2>", ...],
    "seniority": "<seniority level or empty string>",
    "role_summary": "<brief summary or empty string>"
  }},
  ...
]

Return one object per job, in the same order as provided.

Jobs:
{jobs_text}
"""
    
    resp = client.messages.create(
        model="claude-3-5-haiku-20241022",
        max_tokens=2048,
        system="Return ONLY a JSON array as specified. No extra commentary. Extract only information that is clearly present in the data.",
        messages=[{"role": "user", "content": prompt}],
    )
    
    raw = resp.content[0].text.strip()
    try:
        normalized_jobs = json.loads(raw)
    except json.JSONDecodeError as e:
        logging.error("Failed to parse JSON from Claude in normalize_job_listings.")
        logging.error(f"Raw response:\n{raw}")
        raise ValueError("Claude did not return valid JSON in normalize_job_listings.") from e
    
    # Validate and clean results
    result: List[Dict[str, Any]] = []
    jobs_without_company = 0
    for idx, item in enumerate(normalized_jobs):
        company_name = item.get("company_name", "").strip() if isinstance(item.get("company_name"), str) else ""
        
        # If company_name is empty, try to extract from parsed position
        if not company_name and idx < len(parsed_positions):
            fallback_company = parsed_positions[idx].get("company", "").strip()
            if fallback_company and fallback_company.lower() not in ["linkedin", "indeed", "glassdoor", "ziprecruiter", "monster"]:
                company_name = fallback_company
                logging.info(f"Using fallback company name from parsed position: {company_name}")
        
        if not company_name:
            jobs_without_company += 1
            # Log the original data for debugging
            if idx < len(combined_data):
                original = combined_data[idx]["original"]
                parsed = combined_data[idx]["parsed"]
                logging.warning(f"Job {idx+1} has no company_name:")
                logging.warning(f"  Title: {original.get('title', 'N/A')}")
                logging.warning(f"  Snippet: {original.get('snippet', 'N/A')[:200]}")
                logging.warning(f"  Parsed company: {parsed.get('company', 'N/A')}")
        
        normalized = {
            "company_name": company_name,
            "role_title": item.get("role_title", "").strip() if isinstance(item.get("role_title"), str) else "",
            "department": item.get("department", "").strip() if isinstance(item.get("department"), str) else "",
            "required_skills": item.get("required_skills", []) if isinstance(item.get("required_skills"), list) else [],
            "seniority": item.get("seniority", "").strip() if isinstance(item.get("seniority"), str) else "",
            "role_summary": item.get("role_summary", "").strip() if isinstance(item.get("role_summary"), str) else "",
        }
        result.append(normalized)
    
    if jobs_without_company > 0:
        logging.warning(f"WARNING: {jobs_without_company} out of {len(result)} normalized jobs have empty company_name")
    
    logging.info(f"Normalized {len(result)} job listings ({len(result) - jobs_without_company} with company names).")
    return result


def parse_and_normalize_positions(query_result_json: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Parse positions from query results and normalize them into structured job listings.
    
    This is a convenience function that combines parsing and normalization.
    
    Args:
        query_result_json: Dictionary containing search query results with organic_results
    
    Returns:
        List of normalized job dictionaries
    """
    if not isinstance(query_result_json, dict):
        raise TypeError("query_result_json must be a dictionary.")
    
    organic_results = query_result_json.get("organic_results", [])
    if not organic_results:
        logging.warning("No organic_results found in the JSON. Returning empty list.")
        return []
    
    if not isinstance(organic_results, list):
        raise TypeError("organic_results must be a list.")
    
    # Parse positions first
    parsed_positions = llm_parse_positions(organic_results)
    
    # Then normalize them
    normalized_jobs = normalize_job_listings(parsed_positions, organic_results)
    
    return normalized_jobs


# CLI for quick testing

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Parse position information from search query result JSON files."
    )
    parser.add_argument(
        "--input_json",
        type=str,
        required=True,
        help="Path to JSON file containing search query results with organic_results.",
    )
    parser.add_argument(
        "--output_json",
        type=str,
        default=None,
        help="Optional path to save output JSON. If not provided, prints to stdout.",
    )
    args = parser.parse_args()

    with open(args.input_json, "r", encoding="utf-8") as f:
        query_result_json = json.load(f)

    positions = parse_positions_from_json(query_result_json)

    output = json.dumps(positions, indent=2)

    if args.output_json:
        with open(args.output_json, "w", encoding="utf-8") as f:
            f.write(output)
        logging.info(f"Saved {len(positions)} positions to {args.output_json}")
    else:
        print(output)


if __name__ == "__main__":
    main()

### Usage example:
### python positions_parser.py --input_json test_files/positions_query_result.json
### python positions_parser.py --input_json test_files/positions_query_result.json --output_json test_files/parsed_positions.json
