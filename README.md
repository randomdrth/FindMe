# FindMe

An automated AI agent pipeline for job search and cold outreach email generation.

## Overview

FindMe is an end-to-end multi-step AI agent system that:
1. Parses resumes to extract structured information
2. Infers relevant job titles based on candidate profile
3. Queries job positions from search APIs
4. Normalizes job listings into structured JSON
5. Finds relevant people at target companies
6. Resolves email addresses for contacts
7. Generates personalized cold outreach emails

## Pipeline Architecture

The pipeline consists of 7 sequential steps, each implemented as a modular, testable component:

### Step 1: Resume Parsing
- **Input**: Resume PDF file
- **Output**: Structured resume JSON with skills, experience, education, seniority level
- **Module**: `resume_parser.py`
- **Key Functions**: `extract_pdf_text()`, `parse_resume()`, `to_canonical()`

### Step 2: Generate Relevant Job Titles
- **Input**: Parsed resume JSON
- **Output**: List of potential job titles with confidence scores
- **Module**: `role_generator.py`
- **Key Functions**: `generate_roles()`, `llm_generate_roles_from_resume()`

### Step 3: Query Job Positions
- **Input**: List of job titles
- **Output**: Raw job listings from search API
- **Module**: `positions.py`
- **Key Functions**: `search_positions()`

### Step 4: Normalize Job Listings
- **Input**: Raw job listings
- **Output**: Normalized job JSON with:
  - `company_name`
  - `role_title`
  - `department` (if inferable)
  - `required_skills`
  - `seniority`
  - `role_summary`
- **Module**: `positions_parser.py`
- **Key Functions**: `parse_and_normalize_positions()`, `normalize_job_listings()`

### Step 5: Find Relevant People
- **Input**: Normalized job JSON
- **Output**: List of relevant people at companies (prioritized by role)
- **Module**: `profiles.py`, `profiles_parser.py`
- **Key Functions**: `search_profiles()`, `parse_profiles_from_json()`
- **Priority Order**: Hiring Manager → Team Lead → Director/VP → Others

### Step 6: Email Resolution
- **Input**: Person profiles and company name
- **Output**: Resolved email addresses (existing, searched, or generated permutations)
- **Module**: `email_resolver.py`
- **Key Functions**: `resolve_email()`, `resolve_emails_for_profiles()`
- **Email Formats**: `first.last@company.com`, `first@company.com`, `f.last@company.com`, etc.

### Step 7: Email Generation
- **Input**: Resume data, job role, person profile, email info
- **Output**: Professional cold outreach email (subject + body)
- **Module**: `email_generator.py`
- **Key Functions**: `llm_generate_email()`
- **Requirements**: 
  - Must mention candidate university
  - Must express interest in specific role
  - Must explain skills alignment
  - Professional, concise, no hype language/emojis/placeholders

## Usage

### Running the Complete Pipeline

```bash
python pipeline.py --resume resume.pdf --output_dir ./output --output final_results.json
```

**Options:**
- `--resume`: Path to resume PDF file (required)
- `--output_dir`: Directory to save intermediate outputs (optional)
- `--output`: Path to save final results JSON (optional, prints to stdout if not provided)
- `--max_job_titles`: Maximum number of job titles to search (default: 5)
- `--max_results_per_title`: Maximum results per job title (default: 10)
- `--max_profiles_per_job`: Maximum profiles per job (default: 10)

### Running Individual Steps

Each module can be run independently for testing:

```bash
# Step 1: Parse resume
python resume_parser.py -i resume.pdf -o parsed_resume.json

# Step 2: Generate job titles
python role_generator.py --input_json parsed_resume.json

# Step 3: Query positions
python positions.py  # (modify parameters in file)

# Step 4: Normalize positions
python positions_parser.py --input_json positions_query_result.json --output_json normalized_jobs.json

# Step 5: Find profiles
python profiles.py  # (modify parameters in file)

# Step 6: Parse profiles
python profiles_parser.py --input_json profiles_query_result.json --output_json parsed_profiles.json

# Step 7: Resolve emails
python email_resolver.py --profiles_json parsed_profiles.json --company_name "Google" --output_json resolved_profiles.json

# Step 8: Generate email
python email_generator.py --email_info input_email.json --contact_info parsed_profiles.json --resume parsed_resume.json --job_role normalized_jobs.json --output generated_email.json
```

## Output Format

### Final Pipeline Output

```json
{
  "resume_data": { ... },
  "role_mapping": {
    "canonical_roles": ["Data Scientist", "ML Engineer", ...],
    "mappings": [ ... ]
  },
  "normalized_jobs": [
    {
      "company_name": "Google",
      "role_title": "Data Scientist",
      "department": "Engineering",
      "required_skills": ["Python", "SQL", "Machine Learning"],
      "seniority": "Mid-level",
      "role_summary": "..."
    }
  ],
  "resolved_profiles": { ... },
  "generated_emails": [
    {
      "email_source": "generated_permutations",
      "email_candidates": ["john.doe@company.com", ...],
      "email_selected": "john.doe@company.com",
      "subject": "...",
      "body": "...",
      "contact_name": "...",
      "job_title": "...",
      ...
    }
  ],
  "summary": {
    "total_job_titles": 5,
    "total_normalized_jobs": 10,
    "total_profiles": 25,
    "total_emails_generated": 20
  }
}
```

## Configuration

### Environment Variables

Create a `.venv/.env` file with:

```
CLAUDE_API_KEY=your_claude_api_key_here
```

### API Keys

The system uses:
- **Claude API** (Anthropic): For LLM-based parsing and generation
- **ScrapingDog API**: For job position and profile searches (hardcoded in `positions.py` and `profiles.py`)

## Requirements

See `requirements.txt` for full dependency list. Key dependencies:
- `anthropic`: Claude API client
- `PyPDF2`: PDF text extraction
- `requests`: HTTP requests for search APIs
- `python-dotenv`: Environment variable management

## Architecture Principles

1. **Modularity**: Each step is independent and testable
2. **Reusability**: Existing functions are reused wherever possible
3. **Deterministic Outputs**: Consistent JSON schemas across all steps
4. **Error Handling**: Lightweight error handling at each stage
5. **No Hardcoded Values**: Configurable parameters throughout
6. **Production-Ready**: Designed for later productionization

## File Structure

```
FindMe/
├── pipeline.py              # Main pipeline orchestrator
├── resume_parser.py         # Step 1: Resume parsing
├── role_generator.py       # Step 2: Job title generation
├── positions.py            # Step 3: Position queries
├── positions_parser.py      # Step 4: Job normalization
├── profiles.py             # Step 5: Profile queries
├── profiles_parser.py      # Step 5: Profile parsing
├── email_resolver.py       # Step 6: Email resolution
├── email_generator.py      # Step 7: Email generation
├── requirements.txt        # Python dependencies
├── test_files/            # Test data and examples
└── README.md              # This file
```

## Notes

- The pipeline is designed to be deterministic where possible, but LLM-based steps may have some variability
- Email resolution currently generates permutations; online search is planned but not yet implemented
- All intermediate outputs can be saved for debugging and analysis
- The system prioritizes relevant contacts (Hiring Managers, Team Leads, Directors/VPs) when finding people

## License

[Add your license here]
