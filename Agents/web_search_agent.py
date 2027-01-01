import sys
from pathlib import Path

from langchain.tools import tool
from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from Utils.logger import get_logger
from Utils.web_utils import fetch_web_content
from Utils.llm_utils import pick_llm

logger = get_logger(__name__)


@tool
def search_tool(query: str) -> str:
    """Search the web and return relevant page content for the supplied query."""
    logger.info("Web search tool started | query=%s", query)
    try:
        content = fetch_web_content(query)
        logger.info("Web search tool completed | query=%s | characters=%d",
                    query, len(content) if content else 0)
        return content or "No relevant web content was returned."
    except Exception:
        logger.exception("Web search tool failed | query=%s", query)
        return "The web search failed. Please try a different query."


TOOLS = [search_tool]


def build_web_search_agent():
    """Create an agent that can select and execute the web search tool."""
    logger.info("Building web search agent.")
    try:
        llm = pick_llm().pick_agentic_llm(tools=TOOLS)
        prompt = ChatPromptTemplate.from_messages(
            [
                ("system",
                 "You are a helpful web research assistant. Use the search tool "
                 "when current or external information is needed. Summarize the "
                 "returned information clearly and do not invent sources or facts."),
                ("human", "{input}"),
                MessagesPlaceholder(variable_name="agent_scratchpad"),
            ]
        )
        agent = create_tool_calling_agent(llm, TOOLS, prompt)
        executor = AgentExecutor(
            agent=agent,
            tools=TOOLS,
            verbose=False,
            max_iterations=5,
            handle_parsing_errors=True,
            return_intermediate_steps=False,
        )
        logger.info("Web search agent initialized successfully.")
        return executor
    except Exception:
        logger.exception("Failed to initialize web search agent.")
        raise


if __name__ == "__main__":
    query = "What is the latest news on AI?"
    try:
        web_agent = build_web_search_agent()
        logger.info("Running web search agent | query=%s", query)
        result = web_agent.invoke({"input": query})
        print(result.get("output", "No response generated."))
        logger.info("Web search agent run completed.")
    except Exception:
        logger.exception("Web search agent execution failed.")
        raise
