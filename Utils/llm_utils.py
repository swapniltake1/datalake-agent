import os
import sys
from pathlib import Path

from dotenv import load_dotenv

# Ensure project root is importable when this module is run directly.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Load environment variables before initializing provider SDKs.
load_dotenv(override=True)
os.environ.setdefault("GOOGLE_GENAI_HTTP_CLIENT", "httpx")

from Utils.logger import get_logger
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI
from langchain_core.callbacks import BaseCallbackHandler

logger = get_logger(__name__)

google_api_key = os.getenv("GEMINI_API_KEY")
openrouter_api_key = os.getenv("OPENROUTER_API_KEY")


class ModelMonitorCallback(BaseCallbackHandler):
    """Logs model attempts, failures, and successful responses."""

    def __init__(self):
        self.current_provider = "Unknown"
        self.current_model = "unknown"

    def on_chat_model_start(self, serialized, messages, **kwargs):
        model_kwargs = serialized.get("kwargs", {}) if serialized else {}
        self.current_model = (
            model_kwargs.get("model")
            or model_kwargs.get("model_name")
            or "unknown"
        )
        self.current_provider = (
            "OpenRouter"
            if "openrouter" in str(model_kwargs.get("openai_api_base", "")).lower()
            else "Google AI"
        )
        logger.info("Trying model | provider=%s | model=%s",
                    self.current_provider, self.current_model)

    def on_llm_start(self, serialized, prompts, **kwargs):
        model_kwargs = serialized.get("kwargs", {}) if serialized else {}
        self.current_model = (
            model_kwargs.get("model")
            or model_kwargs.get("model_name")
            or "unknown"
        )
        self.current_provider = (
            "OpenRouter"
            if "openrouter" in str(model_kwargs.get("openai_api_base", "")).lower()
            else "Google AI"
        )
        logger.info("Trying model | provider=%s | model=%s",
                    self.current_provider, self.current_model)

    def on_llm_error(self, error, **kwargs):
        logger.warning("Model failed | provider=%s | model=%s | error=%s",
                       self.current_provider, self.current_model, str(error).splitlines()[0][:250])

    def on_llm_end(self, response, **kwargs):
        logger.info("Model completed | provider=%s | model=%s",
                    self.current_provider, self.current_model)


class pick_llm:
    def __init__(self):
        if not google_api_key:
            logger.error("GEMINI_API_KEY is missing from the .env file.")
            raise ValueError("GEMINI_API_KEY is missing from the .env file.")
        if not openrouter_api_key:
            logger.error("OPENROUTER_API_KEY is missing from the .env file.")
            raise ValueError("OPENROUTER_API_KEY is missing from the .env file.")

    def _build_openrouter_llm(self, model_name: str, monitor: BaseCallbackHandler):
        return ChatOpenAI(
            model=model_name,
            api_key=openrouter_api_key,
            base_url="https://openrouter.ai/api/v1",
            temperature=0.2,
            max_tokens=1024,
            max_retries=0,
            callbacks=[monitor],
        )

    def pick_agentic_llm(self, tools=None):
        """
        Build a chat-model fallback chain for agent use.

        Pass tools to bind them to every provider model. This method deliberately
        returns chat messages/tool-call metadata, not a StrOutputParser chain.
        """
        monitor = ModelMonitorCallback()
        logger.info("Initializing agentic LLM fallback chain.")

        google_31b = ChatGoogleGenerativeAI(
            model="gemma-4-31b-it",
            google_api_key=google_api_key,
            temperature=0.2,
            max_output_tokens=1024,
            max_retries=0,
            callbacks=[monitor],
        )

        google_26b = ChatGoogleGenerativeAI(
            model="gemma-4-26b-a4b-it",
            google_api_key=google_api_key,
            temperature=0.2,
            max_output_tokens=1024,
            max_retries=0,
            callbacks=[monitor],
        )

        google_flash_lite = ChatGoogleGenerativeAI(
            model="gemini-3.5-flash-lite",
            google_api_key=google_api_key,
            temperature=0.2,
            max_output_tokens=1024,
            max_retries=0,
            callbacks=[monitor],
        )

        openrouter_models = [
            "google/gemma-4-31b-it:free",
            "google/gemma-4-26b-a4b-it:free",
            "meta-llama/llama-3.3-70b-instruct:free",
            "openrouter/free",
        ]
        openrouter_llms = [
            self._build_openrouter_llm(model_name, monitor)
            for model_name in openrouter_models
        ]

        models = [
            google_31b,
            google_26b,
            google_flash_lite,
            *openrouter_llms,
        ]

        if tools:
            logger.info("Binding %d tool(s) to each agent model.", len(tools))
            try:
                models = [model.bind_tools(tools) for model in models]
            except Exception:
                logger.exception("Failed to bind tools to the agent model chain.")
                raise

        llm_with_fallback = models[0].with_fallbacks(models[1:])
        logger.info("Agentic LLM fallback chain initialized with %d model(s).", len(models))
        return llm_with_fallback


if __name__ == "__main__":
    try:
        obj = pick_llm()
        llm = obj.pick_agentic_llm()
        response = llm.invoke("Explain how RAG works in two sentences.")
        logger.info("Test response received.")
        print(response.content if hasattr(response, "content") else response)
    except Exception:
        logger.exception("Agentic LLM smoke test failed.")
        raise
