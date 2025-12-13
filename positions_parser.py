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
2. company: The company name (may be in the title, displayed_link, or snippet)
3. location: The location where the position is located (city, state, country, etc.) - leave empty if not specified
4. year: The year associated with the position (e.g., 2026, 2025) - leave empty if not specified
5. level: The level of the position (e.g., "Internship", "Senior", "Entry-level", "Junior", "Mid-level", etc.) - leave empty if not specified

Important guidelines:
- Only extract information that is clearly present or can be reasonably inferred from the provided data
- If information is not available or unclear, leave that field as an empty string ""
- Do NOT make up or guess information that isn't present
- For title: Extract a generic, normalized position title - just the core role/field. Remove location, year, company, program names, and other metadata from the title field
- Company name can often be found in the displayed_link (e.g., "careers.twosigma.com" suggests "Two Sigma")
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
