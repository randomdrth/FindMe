# Quick Start Guide

## Prerequisites

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Set up environment variables:
   - Create `.venv/.env` file
   - Add `CLAUDE_API_KEY=your_key_here`

## Running the Application

### Step 1: Start the Backend API

**Open Terminal 1:**
```bash
cd "/Users/siddharthgowda/Documents/Columbia/CSC4995 - AML/FindMe"
python run_api.py
```

You should see:
```
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     Application startup complete.
```

**Verify backend is running:**
```bash
curl http://localhost:8000/health
```

Should return: `{"status":"healthy"}`

### Step 2: Start the Frontend

**Open Terminal 2:**
```bash
cd "/Users/siddharthgowda/Documents/Columbia/CSC4995 - AML/FindMe"
python -m http.server 3000 --directory frontend
```

You should see:
```
Serving HTTP on 0.0.0.0 port 3000 (http://0.0.0.0:3000/) ...
```

### Step 3: Open in Browser

Navigate to: **http://localhost:3000**

## Troubleshooting

### "ERR_CONNECTION_TIMED_OUT" Error

**Problem:** Frontend can't connect to backend

**Solutions:**
1. **Check if backend is running:**
   ```bash
   curl http://localhost:8000/health
   ```
   If this fails, the backend isn't running.

2. **Check backend logs** - Look at Terminal 1 for errors

3. **Verify port 8000 is available:**
   ```bash
   lsof -i :8000
   ```
   If something else is using port 8000, either stop it or change the port in `run_api.py`

4. **Try restarting the backend:**
   - Stop Terminal 1 (Ctrl+C)
   - Start it again: `python run_api.py`

### CORS Errors

If you see CORS errors, make sure:
- Backend `api.py` has CORS middleware enabled (it should)
- You're accessing frontend from `http://localhost:3000` (not `file://`)

### Port Conflicts

If port 8000 or 3000 are in use:

**Change backend port:**
Edit `run_api.py`:
```python
uvicorn.run("backend.api:app", host="0.0.0.0", port=8001, reload=True)
```

Then update `frontend/static/js/main.js`:
```javascript
const API_URL = 'http://localhost:8001/generate-emails';
```

**Change frontend port:**
```bash
python -m http.server 3001 --directory frontend
```

## Testing

### Test Backend Directly
```bash
curl -X POST "http://localhost:8000/generate-emails" \
  -F "resume=@resume.pdf" \
  -F "search_online_emails=false" \
  -F "max_job_titles=3" \
  -F "max_profiles_per_job=3"
```

### Test Frontend
1. Open http://localhost:3000
2. Upload a resume PDF
3. Click "Generate Emails"
4. Wait for results (can take 1-2 minutes)

## Common Issues

1. **Backend not starting:** Check `.venv/.env` file exists with `CLAUDE_API_KEY`
2. **Import errors:** Make sure you're running from project root
3. **File not found:** Make sure resume PDF exists and path is correct
4. **Timeout:** Pipeline can take 1-3 minutes, be patient

