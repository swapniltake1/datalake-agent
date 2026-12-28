from pydantic import BaseModel
from typing import List


class webSeachAgentSchema(BaseModel):
    """Schema for the WebSearchAgent."""
    messages: List[str]  # List of messages exchanged with the agent
    result: List[str]  # search results retrieved by the agent
    
class WebSearchAgentConfig(BaseModel):
    """Configuration for the WebSearchAgent."""

    search_engine: str = "google"  # Default search engine
    max_results: int = 10  # Maximum number of search results to retrieve