# Testing the FindMe Pipeline

## Testing with JSON Resume File

You can test the pipeline using a pre-parsed JSON resume file instead of a PDF. This is useful for:
- Quick testing without needing a PDF
- Testing specific resume configurations
- Debugging pipeline steps

### Basic Usage

```bash
python test_pipeline.py --resume_json test_files/test_resume.json
```

### With All Options

```bash
python test_pipeline.py \
  --resume_json test_files/test_resume.json \
  --max_job_titles 5 \
  --max_profiles_per_job 3 \
  --search_online_emails \
  --output_dir test_outputs/
```

### Arguments

- `--resume_json` (required): Path to JSON file with resume data
- `--max_job_titles`: Maximum number of job titles to process (default: 3)
- `--max_profiles_per_job`: Maximum profiles to find per job (default: 3)
- `--search_online_emails`: Enable online email search via ScrapingDog
- `--output_dir`: Directory to save intermediate outputs

### Example JSON Resume Format

The JSON file should match the canonical resume format:

```json
{
  "skills": ["Python", "SQL", "Machine Learning"],
  "experience": [
    {
      "title": "Data Scientist",
      "company": "Company Name",
      "start_date": "2020-01",
      "end_date": "2022-12",
      "description": "Work description..."
    }
  ],
  "education": [
    {
      "degree": "BS in Computer Science",
      "institution": "University Name",
      "start_date": "2016-09",
      "end_date": "2020-05"
    }
  ],
  "extracted_titles": ["Data Scientist"],
  "seniority_level": "Mid-level"
}
```

### Testing Individual Steps

You can also test individual pipeline components:

```bash
# Test role generation
python role_generator.py --input_json test_files/test_resume.json

# Test email resolution
python email_resolver.py --profiles_json test_files/parsed_profiles.json --company_name "Google"

# Test email generation
python email_generator.py \
  --email_info test_files/input_email.json \
  --contact_info test_files/parsed_profiles.json \
  --resume test_files/test_resume.json \
  --job_role test_files/normalized_jobs.json
```

### Expected Output

The test script will:
1. Load the resume JSON
2. Skip PDF parsing (step 1)
3. Execute steps 2-7 (role inference through email generation)
4. Print a summary of results
5. Save outputs to `output_dir` if specified

### Troubleshooting

- **Missing resume data**: Ensure your JSON has `skills`, `experience`, and `education` fields
- **API errors**: Check that `CLAUDE_API_KEY` is set in `.venv/.env`
- **No job titles**: The role inference step may fail if resume data is incomplete
- **No profiles found**: The people search step depends on job listings being found first

