from langchain_core.messages import AnyMessage
from pydantic import BaseModel



class webSeachAgentSchema(BaseModel):
    """Schema for the WebSearchAgent."""
    messages: list[AnyMessage]  # List of messages exchanged with the agent
    

