# Backend Structure

The backend has been reorganized into a clean, modular structure:

```
backend/
├── __init__.py
├── generators/          # Generate roles and emails
│   ├── __init__.py
│   ├── role_generator.py
│   └── email_generator.py
├── parsers/            # Parse resumes, positions, profiles
│   ├── __init__.py
│   ├── resume_parser.py
│   ├── positions_parser.py
│   └── profiles_parser.py
├── search/             # Search for positions and profiles
│   ├── __init__.py
│   ├── positions.py
│   └── profiles.py
├── resolvers/          # Resolve email addresses
│   ├── __init__.py
│   └── email_resolver.py
└── crewai/            # CrewAI agents, tasks, tools, crew
    ├── __init__.py
    ├── agents.py
    ├── tasks.py
    ├── tools.py
    └── crew.py
```

## Module Responsibilities

### `generators/`
- **role_generator.py**: Infers job titles from resume data
- **email_generator.py**: Generates personalized cold outreach emails

### `parsers/`
- **resume_parser.py**: Parses PDF resumes into structured JSON
- **positions_parser.py**: Parses and normalizes job listings
- **profiles_parser.py**: Parses profile search results

### `search/`
- **positions.py**: Searches for job positions via APIs
- **profiles.py**: Searches for people/profiles via APIs

### `resolvers/`
- **email_resolver.py**: Resolves email addresses using multiple methods

### `crewai/`
- **agents.py**: Defines CrewAI agents (role, goal, backstory)
- **tasks.py**: Defines CrewAI tasks
- **tools.py**: Defines CrewAI tools wrapping business logic
- **crew.py**: Orchestrates the crew and runs the pipeline

## Root Level Files

- **api.py**: FastAPI application (exposed endpoint)
- **pipeline.py**: CLI wrapper for the pipeline
- **test_pipeline.py**: Test script for JSON input
- **test_api.py**: Test script for API

## Import Examples

```python
# From root level (api.py, pipeline.py)
from backend.crewai.crew import run_crew_pipeline
from backend.parsers.resume_parser import extract_pdf_text
from backend.generators.email_generator import llm_generate_email

# Within backend modules
from backend.parsers.resume_parser import parse_resume
from backend.search.positions import search_positions
```

