"""
Simple script to run the API server from the root directory.

Usage:
    python run_api.py
"""

import uvicorn

if __name__ == "__main__":
    uvicorn.run("backend.api:app", host="0.0.0.0", port=8000, reload=True)

