
from tavily import TavilyClient
import os
from dotenv import load_dotenv
load_dotenv()
tavily_api_key = os.getenv("TAVILY_API_KEY")


def fetch_web_content(query: str) -> str:
    """
    Fetches web content based on the provided query.

    Args:
        query (str): The search query to fetch web content for.

    Returns:
        str: The fetched web content as a string.
    """

    tavily_api_key = os.getenv("TAVILY_API_KEY")
    tavily_client = TavilyClient(api_key=tavily_api_key)
    response = tavily_client.search(query=query, num_results=5)

    return str(response['results'])  # Convert the response to a string before returning


if __name__ == "__main__":
    query = "who is Virat Kohli?"
    content = fetch_web_content(query)
    print(content)