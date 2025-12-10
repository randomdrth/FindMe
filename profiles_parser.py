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


def llm_parse_profiles(organic_results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Use Claude to parse organic search results and extract structured profile information.

    For each organic result, extracts:
    - name: The person's name
    - company: The company they work for
    - role: Their job title/role
    - link: The URL to their profile
    - snippet: Personal/professional details about the individual from the snippet field

    Only extracts information that can be reasonably inferred from the provided data.
    Leaves fields empty if information is not available.

    Args:
        organic_results: List of organic search result objects, each containing:
                        title, snippet, link, displayed_link, and other metadata

    Returns:
        List of profile dictionaries, one per organic result
    """
    logging.info(f"Parsing {len(organic_results)} organic results to extract profile information.")

    # Format organic results for the prompt
    results_text = ""
    for idx, result in enumerate(organic_results, 1):
        title = result.get("title", "")
        snippet = result.get("snippet", "")
        link = result.get("link", "")
        displayed_link = result.get("displayed_link", "")
        
        results_text += f"\n--- Result {idx} ---\n"
        results_text += f"Title: {title}\n"
        if snippet:
            results_text += f"Snippet: {snippet}\n"
        if link:
            results_text += f"Link: {link}\n"
        if displayed_link:
            results_text += f"Displayed Link: {displayed_link}\n"

    prompt = f"""
You are parsing search results to extract structured profile information. For each search result provided below, extract the following information if it can be reasonably inferred from the data:

1. name: The person's full name (or as much as available)
2. company: The company/organization they currently work for
3. role: Their current job title or role
4. link: The URL to their profile (use the link field if available)
5. snippet: Personal and professional details about the individual from the snippet field. This should include relevant information about their background, experience, interests, or other notable details. If the snippet contains useful information, include it here. If the snippet is empty or not useful, leave as empty string.

Important guidelines:
- Only extract information that is clearly present or can be reasonably inferred from the provided data
- If information is not available or unclear, leave that field as an empty string ""
- Do NOT make up or guess information that isn't present
- The link should be the actual profile URL (from the "link" field), not a search result URL
- Names may be partial (e.g., "Joemer R.") - that's fine, use what's available
- Company and role information can often be found in the title or snippet
- Be careful to distinguish between current and past companies/roles - prefer current information
- The profile link could be from any platform (LinkedIn, personal website, company page, etc.) - extract it as-is
- For snippet: Extract meaningful personal/professional details from the snippet field. This could include their background, experience, interests, achievements, or other relevant information. Clean it up if needed but preserve the key information.

Return ONLY valid JSON in the following format (a JSON array, not an object):

[
  {{
    "name": "<person's name or empty string>",
    "company": "<company name or empty string>",
    "role": "<job title/role or empty string>",
    "link": "<profile URL or empty string>",
    "snippet": "<personal/professional details from snippet or empty string>"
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
        system="Return ONLY a JSON array as specified. No extra commentary. Extract only information that is clearly present in the data.",
        messages=[{"role": "user", "content": prompt}],
    )

    raw = resp.content[0].text.strip()
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        logging.error("Failed to parse JSON from Claude in llm_parse_profiles.")
        logging.error(f"Raw response:\n{raw}")
        raise ValueError("Claude did not return valid JSON in llm_parse_profiles.") from e

    # Validate and clean the results
    profiles: List[Dict[str, Any]] = []
    for idx, item in enumerate(data):
        # If LLM didn't include snippet, try to get it from original organic result
        snippet_from_llm = item.get("snippet", "").strip() if isinstance(item.get("snippet"), str) else ""
        
        # Fallback: use original snippet if LLM didn't extract it or if it's empty
        original_snippet = ""
        if idx < len(organic_results):
            original_snippet = organic_results[idx].get("snippet", "").strip()
        
        # Use LLM-extracted snippet if available and meaningful, otherwise use original
        final_snippet = snippet_from_llm if snippet_from_llm else original_snippet
        
        profile = {
            "name": item.get("name", "").strip() if isinstance(item.get("name"), str) else "",
            "company": item.get("company", "").strip() if isinstance(item.get("company"), str) else "",
            "role": item.get("role", "").strip() if isinstance(item.get("role"), str) else "",
            "link": item.get("link", "").strip() if isinstance(item.get("link"), str) else "",
            "snippet": final_snippet,
        }
        profiles.append(profile)

    # Ensure we have the same number of profiles as organic results
    if len(profiles) != len(organic_results):
        logging.warning(
            f"Number of parsed profiles ({len(profiles)}) doesn't match "
            f"number of organic results ({len(organic_results)}). "
            f"Some results may have been skipped."
        )

    return profiles


def parse_profiles_from_json(query_result_json: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Parse profiles from a query result JSON file.

    Extracts organic_results and uses LLM to parse profile information.

    Args:
        query_result_json: Dictionary containing search query results with an
                          "organic_results" key containing a list of result objects

    Returns:
        List of profile dictionaries, one per organic result
    """
    if not isinstance(query_result_json, dict):
        raise TypeError("query_result_json must be a dictionary.")

    organic_results = query_result_json.get("organic_results", [])
    if not organic_results:
        logging.warning("No organic_results found in the JSON. Returning empty list.")
        return []

    if not isinstance(organic_results, list):
        raise TypeError("organic_results must be a list.")

    return llm_parse_profiles(organic_results)


# CLI for quick testing

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Parse profile information from search query result JSON files."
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

    profiles = parse_profiles_from_json(query_result_json)

    output = json.dumps(profiles, indent=2)

    if args.output_json:
        with open(args.output_json, "w", encoding="utf-8") as f:
            f.write(output)
        logging.info(f"Saved {len(profiles)} profiles to {args.output_json}")
    else:
        print(output)


if __name__ == "__main__":
    main()

### Usage example:
### python profiles_parser.py --input_json test_files/profiles_query_result.json
### python profiles_parser.py --input_json test_files/profiles_query_result.json --output_json test_files/parsed_profiles.json

