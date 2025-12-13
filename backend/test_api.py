"""
Simple test script for the FindMe API.

Usage:
    python test_api.py
"""

import requests
import json
from pathlib import Path

API_URL = "http://localhost:8000/generate-emails"

def test_api_with_resume(resume_path: str):
    """Test the API with a resume PDF file."""
    print(f"Testing API with resume: {resume_path}")
    print(f"API URL: {API_URL}\n")
    
    # Check if file exists
    if not Path(resume_path).exists():
        print(f"Error: Resume file not found: {resume_path}")
        return
    
    try:
        # Prepare the request
        with open(resume_path, "rb") as f:
            files = {"resume": (Path(resume_path).name, f, "application/pdf")}
            data = {
                "search_online_emails": False,
                "max_job_titles": 3,
                "max_profiles_per_job": 3
            }
            
            print("Sending request...")
            response = requests.post(API_URL, files=files, data=data)
        
        # Check response
        if response.status_code == 200:
            result = response.json()
            print(f"\n✓ Success! Generated {result['total_emails']} emails\n")
            
            # Print each email
            for i, email in enumerate(result["emails"], 1):
                print(f"{'='*80}")
                print(f"Email {i}/{result['total_emails']}")
                print(f"{'='*80}")
                print(f"To: {email['contact_name']} <{email['email_address']}>")
                print(f"Subject: {email['subject']}")
                print(f"\nBody:\n{email['email_content']}")
                print()
        else:
            print(f"✗ Error: {response.status_code}")
            print(f"Response: {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("✗ Error: Could not connect to API. Make sure the server is running on http://localhost:8000")
    except Exception as e:
        print(f"✗ Error: {e}")


def test_health_check():
    """Test the health check endpoint."""
    try:
        response = requests.get("http://localhost:8000/health")
        if response.status_code == 200:
            print("✓ Health check passed:", response.json())
            return True
        else:
            print("✗ Health check failed")
            return False
    except requests.exceptions.ConnectionError:
        print("✗ Server is not running")
        return False


if __name__ == "__main__":
    import sys
    
    # Test health check first
    print("Testing health check...")
    if not test_health_check():
        print("\nPlease start the server first:")
        print("  python api.py")
        print("  or")
        print("  uvicorn api:app --reload")
        sys.exit(1)
    
    print("\n" + "="*80)
    
    # Test with resume
    if len(sys.argv) > 1:
        resume_path = sys.argv[1]
    else:
        # Default to test resume if available
        resume_path = "resume.pdf"
        if not Path(resume_path).exists():
            print("Usage: python test_api.py <path_to_resume.pdf>")
            print("\nOr place a resume.pdf file in the current directory")
            sys.exit(1)
    
    test_api_with_resume(resume_path)

