import requests
import json

API_KEY = "69330f40e99586fef21453c9"
URL = "https://api.scrapingdog.com/google/"

def search_profiles(company, position, output_file="profiles_query_result.json"):
    """
    Calls the ScrapingDog Google Search API to find LinkedIn profiles
    related to a company and position, and optionally saves the result to a JSON file.

    Parameters:
        company (str)
        position (str)
        output_file (str or None): name of the JSON file to write, or None to skip file writing
    """

    query = f"{company} {position} linkedin profile"

    params = {
        "api_key": API_KEY,
        "query": query,
        "results": "10",
        "page": "0",
        "country": "us",
        "language": "en"
    }

    response = requests.get(URL, params=params)

    if response.status_code == 200:
        data = response.json()

        # Write to file if output_file is provided
        if output_file:
            with open(output_file, "w") as f:
                json.dump(data, f, indent=4)

        return data
    else:
        import logging
        logging.error(f"Error querying profiles: {response.status_code} {response.text}")
        return None


# If run directly, this will execute a sample search
if __name__ == "__main__":
    result = search_profiles(
        company="Google",
        position="Software Engineer"
    )
    if result:
        print(json.dumps(result, indent=4))
