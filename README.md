# FindMe

Automated job outreach email generation pipeline powered by AI agents.

## Overview

FindMe is an end-to-end AI agent pipeline that:
1. Parses resumes from PDF files
2. Infers relevant job titles based on candidate experience
3. Searches for open positions matching those titles
4. Normalizes job listings into structured data
5. Finds relevant contacts at target companies
6. Resolves email addresses through multiple methods
7. Generates personalized cold outreach emails

## Tech Stack

### Backend
- **Python 3.10+**
- **FastAPI** - REST API framework
- **CrewAI** - Multi-agent orchestration framework
- **Anthropic Claude** - LLM for parsing, inference, and generation
- **ScrapingDog API** - Web scraping for job searches and email discovery
- **PyPDF2** - PDF parsing
- **Uvicorn** - ASGI server

### Frontend
- **HTML5** - Structure
- **CSS3** - Styling (minimalist black & white design)
- **Vanilla JavaScript** - Client-side logic
- **Drag & Drop API** - File upload interface

## Prerequisites

- Python 3.10 or higher
- API Keys:
  - `CLAUDE_API_KEY` - Anthropic Claude API key
  - `SCRAPINGDOG_API_KEY` - ScrapingDog API key (optional, for enhanced email search)

## Installation

1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd FindMe
   ```

2. Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Set up environment variables:
   Create a `.venv/.env` file:
   ```env
   CLAUDE_API_KEY=your_claude_api_key_here
   SCRAPINGDOG_API_KEY=your_scrapingdog_api_key_here
   ```

## Running the Application

### Start the Backend API

**Terminal 1:**
```bash
python run_api.py
```

The API will be available at `http://localhost:8000`

Verify it's running:
```bash
curl http://localhost:8000/health
```

### Start the Frontend

**Terminal 2:**
```bash
python -m http.server 3000 --directory frontend
```

Open your browser and navigate to: `http://localhost:3000`

## Usage

1. **Upload Resume**: Drag and drop or click to select a PDF resume file
2. **Configure Options**:
   - Toggle "Search online for emails" (slower but more accurate)
   - Set max job titles to infer (default: 3)
   - Set max profiles per job to find (default: 3)
3. **Generate Emails**: Click "Generate Emails" and wait for processing (typically 1-3 minutes)
4. **Review Results**: View generated personalized outreach emails with contact information

## Project Structure

```
FindMe/
├── backend/              # Python backend code
│   ├── api.py           # FastAPI application
│   ├── pipeline.py      # CLI wrapper
│   ├── crewai/         # CrewAI agents, tasks, and orchestration
│   ├── generators/     # Email and role generation
│   ├── parsers/        # Resume, positions, profiles parsing
│   ├── search/         # API searches (jobs, profiles)
│   └── resolvers/      # Email resolution logic
├── frontend/            # Frontend web application
│   ├── index.html      # Main HTML file
│   └── static/
│       ├── css/        # Stylesheets
│       └── js/         # JavaScript
├── run_api.py          # Convenience script to run API
└── requirements.txt   # Python dependencies
```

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

## Testing

Test the API directly:
```bash
curl -X POST "http://localhost:8000/generate-emails" \
  -F "resume=@resume.pdf" \
  -F "search_online_emails=false" \
  -F "max_job_titles=3" \
  -F "max_profiles_per_job=3"
```

## Troubleshooting

- **Connection timeout**: Ensure backend is running on port 8000
- **Import errors**: Make sure you're running from the project root directory
- **API key errors**: Verify `.venv/.env` file exists with correct keys
- **Port conflicts**: Change ports in `run_api.py` and `frontend/static/js/main.js` if needed

## License

[Add your license here]
