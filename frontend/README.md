# FindMe Frontend

Simple, clean frontend for the FindMe job outreach email generator.

## Features

- Resume PDF upload
- Configurable API parameters:
  - Search online for emails (checkbox)
  - Max job titles (number input)
  - Max profiles per job (number input)
- Real-time results display
- Error handling

## Usage

1. Make sure the backend API is running:
   ```bash
   # From project root
   python run_api.py
   # or
   uvicorn backend.api:app --reload
   ```

2. Open `index.html` in a browser, or serve it with a simple HTTP server:
   ```bash
   # Python 3
   python -m http.server 3000 --directory frontend
   
   # Or use any static file server
   ```

3. Navigate to `http://localhost:3000` (or whatever port you used)

## File Structure

```
frontend/
├── index.html           # Main HTML file
├── static/
│   ├── css/
│   │   └── styles.css   # Styling
│   └── js/
│       └── main.js      # JavaScript logic
└── README.md
```

## API Configuration

The frontend connects to the API at `http://localhost:8000` by default. To change this, edit `frontend/static/js/main.js` and update the `API_URL` constant.

