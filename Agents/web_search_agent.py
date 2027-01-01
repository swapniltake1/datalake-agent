import sys
from pathlib import Path

from langchain.tools import tool
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_classic.agents import AgentExecutor, create_tool_calling_agent


PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from Utils.logger import get_logger
from Utils.web_utils import fetch_web_content
from Utils.llm_utils import pick_llm
from models.agent_schemas import webSeachAgentSchema
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langgraph.graph import END, START, StateGraph

logger = get_logger(__name__)


@tool
def search_tool(query: str) -> str:
    """Search the web and return relevant page content for the supplied query."""
       
    content = fetch_web_content(query)
        
    return content 


Tools_list = [search_tool]

#------------------------------LLM--------------------------------

pick_llm_obj = pick_llm()

llm_obj = pick_llm_obj.pick_agentic_llm()

llm_bind = llm_obj.bind_tools(Tools_list)

#-------------------------------AGENT-----------------------------------

def llm_node(state: webSeachAgentSchema) -> webSeachAgentSchema:
    messages_input = state.messages
    
    response = llm_bind.invoke(f"Anser the following question based on the conversation: {str(messages_input)}")

    state.messages = messages_input + [response]

    return state


def tool_node(state: webSeachAgentSchema) -> webSeachAgentSchema:

    messages_input = state.messages

    tool_results = []

    tools_by_name = {tool.name: tool for tool in Tools_list}

    tool_calls = state.messages[-1].tool_calls

    for tool_call in tool_calls:

        tool = tools_by_name[tool_call['name']]

        observation = tool.invoke(tool_call['args'])

        tool_results = tool_results + [ToolMessage(content=observation, tool_call_id=tool_call['id'])]

    state.messages = messages_input + tool_results

    return state

#------------------------------GRAPH-----------------------------------

web_search_agent_graph = StateGraph(webSeachAgentSchema)
web_search_agent_graph.add_node("llm_node", llm_node)
web_search_agent_graph.add_node("tool_node", tool_node)

web_search_agent_graph.add_edge(START, "llm_node")


# function for connditional edge to check if tool call is needed or not
def is_tool_call_needed(state: webSeachAgentSchema) -> bool:
     
     tool_calls = state.messages[-1].tool_calls

     if tool_calls:
         return "tool_node"
     else:
         return "end"

web_search_agent_graph.add_conditional_edges(
    "llm_node", is_tool_call_needed, 
    {
        "tool_node": "tool_node",
          "end": END }
)     

web_search_agent_graph.add_edge("tool_node", "llm_node")

web_search_agent = web_search_agent_graph.compile()



#-------------------------------Test-------------------------


if __name__ == "__main__":

    from IPython.display import display, Image

    img = Image(web_search_agent.get_graph().draw_mermaid_png())

    with open("web_search_agent_graph.png", "wb") as f:
        f.write(img.data)

    query = "What is the capital of France?"

    response = web_search_agent.invoke(
       { "messages": [HumanMessage(content=query)] }
    )

    print(response)


    


     









    





