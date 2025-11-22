import os
from dotenv import load_dotenv
import PyPDF2
from openai import OpenAI
import json

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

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

    response = client.chat.completions.create(
        model="gpt-4.1",
        messages=[
            {"role": "system", "content": "Produce clean JSON only."},
            {"role": "user", "content": prompt}
        ],
        temperature=0
    )

    raw = response.choices[0].message.content
    return json.loads(raw)

if __name__ == "__main__":
    pdf_text = extract_pdf_text("resume.pdf")
    parsed = parse_resume(pdf_text)

    print(json.dumps(parsed, indent=2))
