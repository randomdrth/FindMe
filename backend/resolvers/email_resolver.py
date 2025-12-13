import os
import json
import argparse
import logging
import re
import requests
from typing import List, Dict, Any, Optional

from dotenv import load_dotenv

# setup
load_dotenv(".venv/.env")

logging.basicConfig(
    level=logging.INFO,
    format="[%(levelname)s] %(message)s",
)

# ScrapingDog API configuration - optional, only used when search_online_emails=True
SCRAPINGDOG_API_KEY = os.getenv("SCRAPINGDOG_API_KEY")
SCRAPINGDOG_URL = "https://api.scrapingdog.com/google"


def extract_name_parts(name: str) -> Dict[str, str]:
    """
    Extract first name, last name, and initials from a full name.
    
    Args:
        name: Full name string (e.g., "John Doe", "Mary Jane Smith")
    
    Returns:
        Dictionary with first_name, last_name, first_initial, last_initial
    """
    name = name.strip()
    if not name:
        return {"first_name": "", "last_name": "", "first_initial": "", "last_initial": ""}
    
    parts = name.split()
    first_name = parts[0] if parts else ""
    last_name = parts[-1] if len(parts) > 1 else ""
    
    first_initial = first_name[0].lower() if first_name else ""
    last_initial = last_name[0].lower() if last_name else ""
    
    return {
        "first_name": first_name.lower(),
        "last_name": last_name.lower(),
        "first_initial": first_initial,
        "last_initial": last_initial,
    }


def normalize_company_domain(company_name: str) -> str:
    """
    Convert company name to likely email domain.
    
    Examples:
        "Google" -> "google.com"
        "Microsoft Corporation" -> "microsoft.com"
        "Two Sigma" -> "twosigma.com"
        "Boston Consulting Group" -> "bcg.com"
    
    Args:
        company_name: Company name string
    
    Returns:
        Normalized domain string
    """
    # Remove common suffixes and normalize
    company = company_name.strip().lower()
    
    # Special handling for BCG
    if "bcg" in company or "boston consulting" in company:
        return "bcg.com"
    
    # Remove common suffixes
    suffixes = [
        " inc", " inc.", " incorporated", " corp", " corp.", " corporation",
        " llc", " ltd", " ltd.", " limited", " company", " co", " co.",
        " technologies", " tech", " systems", " solutions", " group",
        " holdings", " international", " intl", " intl."
    ]
    
    for suffix in suffixes:
        if company.endswith(suffix):
            company = company[:-len(suffix)].strip()
    
    # Replace spaces and special characters
    company = re.sub(r'[^a-z0-9\s]', '', company)
    company = re.sub(r'\s+', '', company)  # Remove all spaces
    
    return f"{company}.com"


def generate_email_permutations(name_parts: Dict[str, str], domain: str) -> List[str]:
    """
    Generate common email format permutations.
    
    Formats generated:
    1. first.last@domain.com
    2. first@domain.com
    3. f.last@domain.com
    4. firstl@domain.com
    5. flast@domain.com
    6. first_last@domain.com
    7. f_last@domain.com
    
    Args:
        name_parts: Dictionary with first_name, last_name, first_initial, last_initial
        domain: Email domain (e.g., "google.com")
    
    Returns:
        List of email address strings
    """
    first = name_parts["first_name"]
    last = name_parts["last_name"]
    f_init = name_parts["first_initial"]
    l_init = name_parts["last_initial"]
    
    permutations = []
    
    if first and last:
        # first.last@domain.com
        permutations.append(f"{first}.{last}@{domain}")
        # first@domain.com
        permutations.append(f"{first}@{domain}")
        # f.last@domain.com
        if f_init:
            permutations.append(f"{f_init}.{last}@{domain}")
        # firstl@domain.com
        permutations.append(f"{first}{l_init}@{domain}")
        # flast@domain.com
        if f_init:
            permutations.append(f"{f_init}{last}@{domain}")
        # first_last@domain.com
        permutations.append(f"{first}_{last}@{domain}")
        # f_last@domain.com
        if f_init:
            permutations.append(f"{f_init}_{last}@{domain}")
    
    # Remove duplicates while preserving order
    seen = set()
    unique_permutations = []
    for email in permutations:
        if email not in seen:
            seen.add(email)
            unique_permutations.append(email)
    
    return unique_permutations


def extract_email_from_json(data: Dict[str, Any]) -> Optional[str]:
    """
    Extract any email that already exists in the JSON data.
    
    Args:
        data: Dictionary that may contain email addresses
    
    Returns:
        First email found, or None
    """
    text_blob = str(data)
    matches = re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text_blob)
    return matches[0] if matches else None


def scrape_email_google(full_name: str, company: str) -> Optional[str]:
    """
    Scrape Google via ScrapingDog to find email.
    
    Args:
        full_name: Full name of the person
        company: Company name
    
    Returns:
        Email address if found, None otherwise
    """
    if not SCRAPINGDOG_API_KEY:
        logging.warning("SCRAPINGDOG_API_KEY not set. Cannot search for emails online.")
        return None
    
    query = f"{full_name} {company} email"
    params = {
        "api_key": SCRAPINGDOG_API_KEY,
        "q": query,
        "country": "us",
        "advance_search": "true",
        "domain": "google.com"
    }
    
    try:
        response = requests.get(SCRAPINGDOG_URL, params=params, timeout=10)
        if response.status_code != 200:
            logging.warning(f"ScrapingDog API returned status {response.status_code}")
            return None
        
        data = response.json()
        text_blob = str(data)
        matches = re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text_blob)
        return matches[0] if matches else None
    except Exception as e:
        logging.warning(f"Error scraping email via ScrapingDog: {e}")
        return None


def resolve_email(
    person: Dict[str, Any],
    company_name: str,
    search_online: bool = False
) -> Dict[str, Any]:
    """
    Resolve email address for a person at a company.
    
    Priority:
    1. If email exists in person data → use it
    2. Else if search_online is True → search online via ScrapingDog
    3. Else → generate email permutations
    
    Args:
        person: Dictionary with name, company, role, link, snippet, and optionally email
        company_name: Company name for domain generation
        search_online: Whether to attempt online search via ScrapingDog
    
    Returns:
        Dictionary with:
        - email_source: "existing_data", "scrapingdog_google", or "generated_permutations"
        - email_candidates: List of email addresses (array if multiple candidates)
        - email_selected: Single selected email (first candidate)
    """
    name = person.get("name", "").strip()
    
    # Priority 1: Extract email from JSON if available
    existing_email = extract_email_from_json(person)
    if existing_email:
        logging.info(f"Using existing email for {name}: {existing_email}")
        return {
            "email_source": "existing_data",
            "email_candidates": [existing_email],
            "email_selected": existing_email,
        }
    
    # Priority 2: Search online via ScrapingDog (only if API key is available)
    if search_online:
        if not SCRAPINGDOG_API_KEY:
            logging.warning("SCRAPINGDOG_API_KEY not set. Skipping online email search.")
        else:
            scraped_email = scrape_email_google(name, company_name)
            if scraped_email:
                logging.info(f"Found email via ScrapingDog for {name}: {scraped_email}")
                return {
                    "email_source": "scrapingdog_google",
                    "email_candidates": [scraped_email],
                    "email_selected": scraped_email,
                }
            logging.info(f"ScrapingDog search did not find email for {name}, falling back to permutations.")
    
    # Priority 3: Generate email permutations
    if not name:
        logging.warning("No name provided, cannot generate email permutations.")
        return {
            "email_source": "generated_permutations",
            "email_candidates": [],
            "email_selected": "",
        }
    
    name_parts = extract_name_parts(name)
    domain = normalize_company_domain(company_name)
    email_candidates = generate_email_permutations(name_parts, domain)
    
    if not email_candidates:
        logging.warning(f"Could not generate email permutations for {name} at {company_name}.")
        return {
            "email_source": "generated_permutations",
            "email_candidates": [],
            "email_selected": "",
        }
    
    # Select first candidate as the most likely
    email_selected = email_candidates[0]
    
    logging.info(f"Generated {len(email_candidates)} email permutations for {name} at {company_name}.")
    logging.info(f"Selected: {email_selected}")
    
    return {
        "email_source": "generated_permutations",
        "email_candidates": email_candidates,
        "email_selected": email_selected,
    }


def prioritize_relevant_people(profiles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Prioritize profiles based on target roles.
    
    Priority order (lower number = higher priority):
    1. Hiring Manager / Recruiter
    2. Team Lead / Team Leader
    3. Director / VP / Head of (Engineering/Data/Product)
    4. Manager / Senior roles in relevant departments
    5. Other roles
    
    Args:
        profiles: List of profile dictionaries with name, company, role, link, snippet
    
    Returns:
        List of profiles sorted by priority
    """
    def get_priority(profile: Dict[str, Any]) -> int:
        role = (profile.get("role", "") or "").lower()
        snippet = (profile.get("snippet", "") or "").lower()
        combined = f"{role} {snippet}"
        
        # Priority 1: Hiring Manager / Recruiter
        if any(kw in combined for kw in ["hiring manager", "recruiter", "talent acquisition"]):
            return 1
        
        # Priority 2: Team Lead / Team Leader
        if any(kw in combined for kw in ["team lead", "team leader", "tech lead", "engineering lead"]):
            return 2
        
        # Priority 3: Director / VP / Head of (Engineering/Data/Product)
        if any(kw in combined for kw in ["director", "vp", "vice president", "head of"]):
            # Check if it's in a relevant department
            if any(dept in combined for dept in ["engineering", "data", "product", "analytics", "machine learning"]):
                return 3
        
        # Priority 4: Manager / Senior roles in relevant departments
        if any(kw in combined for kw in ["manager", "senior", "staff", "principal"]):
            if any(dept in combined for dept in ["engineering", "data", "product", "analytics", "machine learning"]):
                return 4
        
        # Priority 5: Other roles
        return 100
    
    # Sort by priority (lower number = higher priority)
    sorted_profiles = sorted(profiles, key=get_priority)
    
    logging.info(f"Prioritized {len(sorted_profiles)} profiles.")
    return sorted_profiles


def resolve_emails_for_profiles(
    profiles: List[Dict[str, Any]],
    company_name: str,
    search_online: bool = False
) -> List[Dict[str, Any]]:
    """
    Resolve emails for a list of profiles.
    
    Args:
        profiles: List of profile dictionaries
        company_name: Company name for domain generation
        search_online: Whether to attempt online search
    
    Returns:
        List of profiles with added email resolution information
    """
    resolved_profiles = []
    
    for profile in profiles:
        email_info = resolve_email(profile, company_name, search_online)
        
        # Merge email info into profile
        resolved_profile = {
            **profile,
            **email_info,
        }
        
        resolved_profiles.append(resolved_profile)
    
    return resolved_profiles


# CLI for quick testing

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Resolve email addresses for profiles using various methods."
    )
    parser.add_argument(
        "--profiles_json",
        type=str,
        required=True,
        help="Path to JSON file with profiles (list of profile objects).",
    )
    parser.add_argument(
        "--company_name",
        type=str,
        required=True,
        help="Company name for email domain generation.",
    )
    parser.add_argument(
        "--output_json",
        type=str,
        default=None,
        help="Optional path to save output JSON. If not provided, prints to stdout.",
    )
    parser.add_argument(
        "--search_online",
        action="store_true",
        help="Attempt online search for emails (not implemented yet).",
    )
    args = parser.parse_args()
    
    with open(args.profiles_json, "r", encoding="utf-8") as f:
        profiles_data = json.load(f)
    
    # Handle both list and single object formats
    if isinstance(profiles_data, list):
        profiles = profiles_data
    elif isinstance(profiles_data, dict):
        profiles = [profiles_data]
    else:
        raise TypeError("profiles_json must contain a list or dict.")
    
    resolved_profiles = resolve_emails_for_profiles(
        profiles,
        args.company_name,
        args.search_online
    )
    
    output = json.dumps(resolved_profiles, indent=2)
    
    if args.output_json:
        with open(args.output_json, "w", encoding="utf-8") as f:
            f.write(output)
        logging.info(f"Saved {len(resolved_profiles)} resolved profiles to {args.output_json}")
    else:
        print(output)


if __name__ == "__main__":
    main()

### Usage example:
### python email_resolver.py --profiles_json test_files/parsed_profiles.json --company_name "Google"
### python email_resolver.py --profiles_json test_files/parsed_profiles.json --company_name "Google" --output_json test_files/resolved_profiles.json

