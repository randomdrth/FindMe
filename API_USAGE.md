# FindMe API Usage Guide

## Starting the API Server

### Option 1: Using Python directly
```bash
python api.py
```

### Option 2: Using uvicorn (recommended for production)
```bash
uvicorn api:app --host 0.0.0.0 --port 8000 --reload
```

The `--reload` flag enables auto-reload on code changes (useful for development).

The server will start on `http://localhost:8000`

## Testing the API

### Method 1: Using the Test Script

```bash
# Test with default resume.pdf
python test_api.py

# Test with specific resume
python test_api.py path/to/your/resume.pdf
```

### Method 2: Using curl

```bash
curl -X POST "http://localhost:8000/generate-emails" \
  -F "resume=@resume.pdf" \
  -F "search_online_emails=false" \
  -F "max_job_titles=3" \
  -F "max_profiles_per_job=3"
```

### Method 3: Using Python requests

```python
import requests

with open("resume.pdf", "rb") as f:
    response = requests.post(
        "http://localhost:8000/generate-emails",
        files={"resume": f},
        data={
            "search_online_emails": False,
            "max_job_titles": 3,
            "max_profiles_per_job": 3
        }
    )

if response.status_code == 200:
    result = response.json()
    print(f"Generated {result['total_emails']} emails")
    
    for email in result["emails"]:
        print(f"\nTo: {email['contact_name']} ({email['email_address']})")
        print(f"Subject: {email['subject']}")
        print(f"Body:\n{email['email_content']}")
else:
    print(f"Error: {response.status_code}")
    print(response.text)
```

### Method 4: Using the Interactive API Docs

1. Start the server
2. Open your browser and go to: `http://localhost:8000/docs`
3. You'll see Swagger UI with interactive API documentation
4. Click on `/generate-emails` endpoint
5. Click "Try it out"
6. Upload your resume PDF file
7. Set the optional parameters
8. Click "Execute"

### Method 5: Using httpie (if installed)

```bash
http POST http://localhost:8000/generate-emails \
  resume@resume.pdf \
  search_online_emails:=false \
  max_job_titles:=3 \
  max_profiles_per_job:=3
```

## API Endpoints

### POST `/generate-emails`

**Description:** Generate cold outreach emails from a resume PDF

**Parameters:**
- `resume` (file, required): PDF resume file
- `search_online_emails` (boolean, optional): Search online for emails via ScrapingDog (default: false)
- `max_job_titles` (integer, optional): Maximum number of job titles to process (default: 3)
- `max_profiles_per_job` (integer, optional): Maximum profiles to find per job (default: 3)

**Response:**
```json
{
  "emails": [
    {
      "contact_name": "John Doe",
      "subject": "Data Scientist Opportunity at Google",
      "email_content": "Dear John,\n\nI am writing to express...",
      "email_address": "john.doe@google.com"
    }
  ],
  "total_emails": 1
}
```

### GET `/health`

**Description:** Health check endpoint

**Response:**
```json
{
  "status": "healthy"
}
```

## Example Workflow

1. **Start the server:**
   ```bash
   uvicorn api:app --reload
   ```

2. **In another terminal, test it:**
   ```bash
   python test_api.py resume.pdf
   ```

3. **Or use curl:**
   ```bash
   curl -X POST "http://localhost:8000/generate-emails" \
     -F "resume=@resume.pdf" | jq
   ```

## Troubleshooting

### Server won't start
- Make sure port 8000 is not already in use
- Check that all dependencies are installed: `pip install -r requirements.txt`
- Verify `.venv/.env` file exists with `CLAUDE_API_KEY` set

### API returns 500 error
- Check server logs for detailed error messages
- Verify the resume PDF is valid
- Ensure API keys are configured correctly

### Connection refused
- Make sure the server is running
- Check the URL (should be `http://localhost:8000`)
- Verify firewall settings

## Production Deployment

For production, use a production ASGI server:

```bash
uvicorn api:app --host 0.0.0.0 --port 8000 --workers 4
```

Or use gunicorn with uvicorn workers:

```bash
gunicorn api:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

