import os
from dotenv import load_dotenv
import PyPDF2
from anthropic import Anthropic
import json

load_dotenv(".venv/.env")
client = Anthropic(api_key=os.getenv("CLAUDE_API_KEY"))

# def extract_pdf_text(pdf_path: str) -> str:
#     with open(pdf_path, "rb") as f:
#         reader = PyPDF2.PdfReader(f)
#         pages = [page.extract_text() for page in reader.pages]
#     return "\n".join(pages)

# def parse_resume(text: str) -> dict:
#     prompt = f"""
#     Parse the following resume text into structured JSON with:
#     - name
#     - email
#     - phone
#     - summary
#     - skills (list)
#     - experience (each entry: title, company, start_date, end_date, description)
#     - projects (name, description, tech)
#     - education (degree, institution, start_date, end_date)
#     - certifications (if any)

#     Return ONLY valid JSON.

#     Resume text:
#     {text}
#     """

#     response = client.messages.create(
#         model="claude-3-5-haiku-20241022",
#         max_tokens=4096,
#         system="Produce clean JSON only.",
#         messages=[
#             {"role": "user", "content": prompt}
#         ]
#     )

#     raw = response.content[0].text
#     return json.loads(raw)

# if __name__ == "__main__":
#     pdf_text = extract_pdf_text("resume.pdf")
#     parsed = parse_resume(pdf_text)

#     print(json.dumps(parsed, indent=2))


### gpt suggested improvements:
# 1. page.extract_text() can return None, so we should handle that case.
# 2. added error handling for JSON parsing and basic validation
# 3. separate “raw parse” from “canonical output”

import os
import json
import argparse
import logging
from typing import Dict, Any, List

from dotenv import load_dotenv
from anthropic import Anthropic
import PyPDF2


# setup

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="[%(levelname)s] %(message)s",
)

CLAUDE_API_KEY = os.getenv("CLAUDE_API_KEY")
if not CLAUDE_API_KEY:
    raise RuntimeError("CLAUDE_API_KEY is not set in the environment or .env file.")

client = Anthropic(api_key=CLAUDE_API_KEY)

# pdf extraction

def extract_pdf_text(pdf_path: str) -> str:
    """
    Extract text from all pages of a PDF.

    Handles pages that return None from extract_text().
    """
    logging.info(f"Extracting text from PDF: {pdf_path}")

    with open(pdf_path, "rb") as f:
        reader = PyPDF2.PdfReader(f)
        pages: List[str] = []

        for i, page in enumerate(reader.pages):
            text = page.extract_text() or ""
            if not text.strip():
                logging.warning(f"Page {i} returned no text.")
            pages.append(text)

    combined = "\n\n".join(pages)
    logging.info(f"Extracted {len(combined)} characters from PDF.")
    return combined


# resume parsing via Claude

def parse_resume(text: str) -> Dict[str, Any]:
    """
    Call Claude to parse the resume text into a structured JSON object.

    This function expects the model to return a single valid JSON object.
    """
    logging.info("Sending resume text to Claude for parsing.")

    prompt = f"""
You are a resume parsing service.

Extract the following fields from the resume text and return ONLY a single valid JSON object,
with no additional commentary or formatting:

{{
  "name": string or null,
  "email": string or null,
  "phone": string or null,
  "summary": string or null,
  "skills": [string],
  "experience": [
    {{
      "title": string,
      "company": string or null,
      "start_date": string or null,
      "end_date": string or null,
      "description": string or null
    }}
  ],
  "projects": [
    {{
      "name": string,
      "description": string or null,
      "tech": [string]
    }}
  ],
  "education": [
    {{
      "degree": string or null,
      "institution": string or null,
      "start_date": string or null,
      "end_date": string or null
    }}
  ],
  "certifications": [string],
  "seniority_level": string or null
}}

Resume text:
{text}
"""

    response = client.messages.create(
        model="claude-3-5-haiku-20241022",
        max_tokens=2048,
        system="Return ONLY a single JSON object. No explanations, no markdown.",
        messages=[{"role": "user", "content": prompt}],
    )

    raw = response.content[0].text.strip()

    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as e:
        logging.error("Claude did not return valid JSON.")
        logging.error(f"Raw response:\n{raw}")
        raise ValueError("Failed to parse JSON from Claude response.") from e

    logging.info("Successfully parsed resume JSON from Claude.")
    return parsed


# canonical output adapter

def to_canonical(parsed: Dict[str, Any]) -> Dict[str, Any]:
    """
    Convert the raw parsed resume into the canonical structure expected
    by downstream agents:

    {
      "skills": [...],
      "experience": [...],
      "extracted_titles": [...],
      "education": [...]
    }
    """
    experience = parsed.get("experience") or []
    if not isinstance(experience, list):
        logging.warning("Experience field is not a list; coercing to empty list.")
        experience = []

    # Extract distinct, non-empty titles
    titles_set = {
        (entry.get("title") or "").strip()
        for entry in experience
        if isinstance(entry, dict) and entry.get("title")
    }
    extracted_titles = sorted(t for t in titles_set if t)

    skills = parsed.get("skills") or []
    if not isinstance(skills, list):
        logging.warning("Skills field is not a list; coercing to empty list.")
        skills = []

    education = parsed.get("education") or []
    if not isinstance(education, list):
        logging.warning("Education field is not a list; coercing to empty list.")
        education = []

    # Extract seniority level from parsed resume
    seniority_level = parsed.get("seniority_level")
    if seniority_level and isinstance(seniority_level, str):
        seniority_level = seniority_level.strip()
    else:
        seniority_level = None

    canonical = {
        "skills": skills,
        "experience": experience,
        "extracted_titles": extracted_titles,
        "education": education,
        "seniority_level": seniority_level,
    }

    logging.info(
        f"Canonical resume created with "
        f"{len(skills)} skills, {len(experience)} experiences, "
        f"{len(extracted_titles)} extracted titles, {len(education)} education entries, "
        f"seniority_level: {seniority_level}."
    )

    return canonical

# main

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Parse a resume PDF into structured JSON for FindMe."
    )
    parser.add_argument(
        "-i",
        "--input",
        type=str,
        default="resume.pdf",
        help="Path to the input resume PDF (default: resume.pdf)",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=str,
        default=None,
        help="Optional path to save the canonical JSON output.",
    )
    args = parser.parse_args()

    pdf_text = extract_pdf_text(args.input)
    parsed = parse_resume(pdf_text)
    canonical = to_canonical(parsed)

    pretty = json.dumps(canonical, indent=2)
    print(pretty)

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(pretty)
        logging.info(f"Canonical JSON written to {args.output}")


if __name__ == "__main__":
    main()
