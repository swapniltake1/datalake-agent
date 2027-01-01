import sys, os
sys.path.append(os.path.abspath(os.path.join(os.path.abspath(__file__), "..", "..")))

from langchain.tools import tool
from Utils.web_utils import fetch_web_content
from Utils.llm_utils import pick_llm

#--------------------------- Tools --------------------------
 
@tool
def search_tool(query: str) -> str:
    """
    what is does:
    A tool that fetches web content based on the provided query.

    Args:
        query (str): The search query to fetch web content for.

    Returns:
        str: The fetched web content as a string.
    """

    return fetch_web_content(query)


Tools_list = [search_tool]

#--------------------------- LLM --------------------------

llmOBJ = pick_llm()

llm_obj = llmOBJ.pick_agentic_llm()

llm_bind = llm_obj.bind_tool(Tools_list)




#--------------------------- Main --------------------------

if __name__ == "__main__":
    # Example usage of the search_tool function
    query = "what is the latest news on AI?"
    result = llm_bind.invoke(query)
    print(result)