import os
from dotenv import load_dotenv
import PyPDF2
from anthropic import Anthropic
import json

load_dotenv()
client = Anthropic(api_key=os.getenv("CLAUDE_API_KEY"))

def extract_pdf_text(pdf_path: str) -> str:
    with open(pdf_path, "rb") as f:
        reader = PyPDF2.PdfReader(f)
        pages = [page.extract_text() for page in reader.pages]
    return "\n".join(pages)

def parse_resume(text: str) -> dict:
    prompt = f"""
    Parse the following resume text into structured JSON with:
    - name
    - email
    - phone
    - summary
    - skills (list)
    - experience (each entry: title, company, start_date, end_date, description)
    - projects (name, description, tech)
    - education (degree, institution, start_date, end_date)
    - certifications (if any)

    Return ONLY valid JSON.

    Resume text:
    {text}
    """

    response = client.messages.create(
        model="claude-3-5-haiku-20241022",
        max_tokens=4096,
        system="Produce clean JSON only.",
        messages=[
            {"role": "user", "content": prompt}
        ]
    )

    raw = response.content[0].text
    return json.loads(raw)

if __name__ == "__main__":
    pdf_text = extract_pdf_text("resume.pdf")
    parsed = parse_resume(pdf_text)

    print(json.dumps(parsed, indent=2))
