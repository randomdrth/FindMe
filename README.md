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

**Note**: `langchain-anthropic` is included as a dependency because CrewAI agents require LangChain-compatible LLM objects, but we're not directly using LangChain as a framework.

### Frontend
- **HTML5** - Structure
- **CSS3** - Styling (minimalist black & white design)
- **Vanilla JavaScript** - Client-side logic
- **Drag & Drop API** - File upload interface

## Prerequisites

- Python 3.10 or higher
- API Keys:
  - `CLAUDE_API_KEY` - Anthropic Claude API key
  - `SCRAPINGDOG_API_KEY` - ScrapingDog API key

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
   Copy the sample environment file and fill in your API keys:
   ```bash
   cp env.sample .venv/.env
   ```
   Then edit `.venv/.env` and add your actual API keys. See `env.sample` for details on which keys are required vs optional.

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
   - Toggle "Use LinkedIn messages only" to generate LinkedIn messages instead of emails (when LinkedIn profiles are available)
   - Set max job titles to infer (default: 3)
   - Set max profiles per job to find (default: 3)
3. **Generate Emails**: Click "Generate Emails" and wait for processing (typically 1-3 minutes)
4. **Review Results**: View generated personalized outreach emails or LinkedIn messages with contact information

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
- `search_online_emails` (form): Boolean (default: false)
- `use_linkedin_messages` (form): Boolean (default: false) - Generate LinkedIn messages instead of emails when LinkedIn profiles are available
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
      "email_address": "john.doe@company.com",
      "contact_company": "Company Name",
      "job_title": "Data Scientist",
      "job_company": "Company Name"
    }
  ],
  "linkedin_messages": [
    {
      "contact_name": "Jane Smith",
      "linkedin_url": "https://www.linkedin.com/in/jane-smith",
      "message": "Hi Jane...",
      "connection_request_note": "Brief connection note..."
    }
  ],
  "total_emails": 1,
  "total_linkedin_messages": 1
}
```

## Testing

Test the API directly:
```bash
curl -X POST "http://localhost:8000/generate-emails" \
  -F "resume=@resume.pdf" \
  -F "search_online_emails=false" \
  -F "use_linkedin_messages=false" \
  -F "max_job_titles=3" \
  -F "max_profiles_per_job=3"
```

## Troubleshooting

- **Connection timeout**: Ensure backend is running on port 8000
- **Import errors**: Make sure you're running from the project root directory and virtual environment is activated
- **API key errors**: Verify `.venv/.env` file exists with all required keys set. Your `.venv/.env` file should look like:
  ```env
  CLAUDE_API_KEY=your_claude_api_key_here
  SCRAPINGDOG_API_KEY=your_scrapingdog_api_key_here
  ```
  **Note**: `ANTHROPIC_API_KEY` is automatically set from `CLAUDE_API_KEY`. **Warning**: If you still encounter `ANTHROPIC_API_KEY is required` errors, add `ANTHROPIC_API_KEY` with the same value as `CLAUDE_API_KEY`:
  ```env
  CLAUDE_API_KEY=your_claude_api_key_here
  ANTHROPIC_API_KEY=your_claude_api_key_here
  SCRAPINGDOG_API_KEY=your_scrapingdog_api_key_here
  ```
- **Port conflicts**: Change ports in `run_api.py` and `frontend/static/js/main.js` if needed
- **Missing langchain-anthropic**: Run `pip install langchain-anthropic` if you get import errors related to ChatAnthropic

## License

MIT License

Copyright (c) 2025 FindMe

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
