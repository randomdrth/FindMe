import requests
import json

API_KEY = "69330f40e99586fef21453c9"
URL = "https://api.scrapingdog.com/google/"

def search_positions(title, season, role, year, output_file="positions_query_result.json"):
    """
    Calls the ScrapingDog Google Search API with the given parameters
    and optionally writes the JSON result to a file.

    Parameters:
        title (str)
        season (str)
        role (str)
        year (int or str)
        output_file (str or None): name of the JSON file to write, or None to skip file writing
    """

    query = f"{title} {season} {role} position {year}"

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
        positions_data = response.json()

        # write to file if output_file is provided
        if output_file:
            with open(output_file, "w") as f:
                json.dump(positions_data, f, indent=4)

        return positions_data
    else:
        import logging
        logging.error(f"Error querying positions: {response.status_code} {response.text}")
        return None


# If you want to allow running this file directly:
if __name__ == "__main__":
    # Example usage: change these or remove this block
    result = search_positions(
        title="Data Science",
        season="summer",
        role="internship",
        year="2026"
    )
    if result:
        print(json.dumps(result, indent=4))
