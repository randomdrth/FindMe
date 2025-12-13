# FindMe Project Structure

## Overview

Clean separation between backend (Python) and frontend (HTML/CSS/JavaScript).

```
FindMe/
├── backend/              # All Python code
│   ├── api.py           # FastAPI application
│   ├── pipeline.py      # CLI wrapper
│   ├── test_pipeline.py # Test script
│   ├── test_api.py      # API test script
│   ├── generators/      # Role and email generation
│   ├── parsers/         # Resume, positions, profiles parsing
│   ├── search/          # API searches
│   ├── resolvers/       # Email resolution
│   └── crewai/         # CrewAI orchestration
├── frontend/            # All frontend code
│   ├── index.html       # Main HTML file
│   └── static/
│       ├── css/
│       │   └── styles.css
│       └── js/
│           └── main.js
├── run_api.py          # Convenience script to run API
├── requirements.txt    # Python dependencies
└── README.md
```

## Running the Application

### Backend (API Server)

```bash
# Option 1: Using convenience script
python run_api.py

# Option 2: Using uvicorn directly
uvicorn backend.api:app --reload

# Option 3: From backend directory
cd backend
python api.py
```

The API will be available at `http://localhost:8000`

### Frontend

```bash
# Option 1: Simple Python HTTP server
python -m http.server 3000 --directory frontend

# Option 2: Any static file server
cd frontend
# Then serve index.html with your preferred server
```

Open `http://localhost:3000` in your browser.

## API Endpoint

**POST** `/generate-emails`

**Request:**
- `resume` (file): PDF resume file
- `search_online_emails` (form): Boolean
- `max_job_titles` (form): Integer (default: 3)
- `max_profiles_per_job` (form): Integer (default: 3)

**Response:**
```json
{
  "emails": [
    {
      "contact_name": "John Doe",
      "subject": "Data Scientist Opportunity...",
      "email_content": "Dear John...",
      "email_address": "john.doe@company.com"
    }
  ],
  "total_emails": 1
}
```

## Development

### Backend Development
- All Python code is in `backend/`
- API endpoint: `backend/api.py`
- Pipeline logic: `backend/crewai/crew.py`

### Frontend Development
- All frontend code is in `frontend/`
- Main file: `frontend/index.html`
- JavaScript: `frontend/static/js/main.js`
- Styles: `frontend/static/css/styles.css`

## Testing

```bash
# Test API
python backend/test_api.py resume.pdf

# Test pipeline with JSON
python backend/test_pipeline.py --resume_json test_files/test_resume.json
```

