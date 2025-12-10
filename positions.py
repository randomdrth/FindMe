import requests
import json

API_KEY = "69330f40e99586fef21453c9"
URL = "https://api.scrapingdog.com/google/"

def search_positions(title, season, role, year, output_file="positions_query_result.json"):
    """
    Calls the ScrapingDog Google Search API with the given parameters
    and writes the JSON result to a file.

    Parameters:
        title (str)
        season (str)
        role (str)
        year (int or str)
        output_file (str): name of the JSON file to write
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

        # print preview in readable format
        print(json.dumps(positions_data, indent=4))

        # write to file
        with open(output_file, "w") as f:
            json.dump(positions_data, f, indent=4)

        return positions_data
    else:
        print("Error:", response.status_code, response.text)
        return None


# If you want to allow running this file directly:
if __name__ == "__main__":
    # Example usage: change these or remove this block
    search_positions(
        title="Data Science",
        season="summer",
        role="internship",
        year="2026"
    )
