import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Ensure project root is in sys.path so `from Utils.logger import get_logger` works when run directly
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# 1. Load .env and set HTTP client BEFORE importing Google modules
load_dotenv(override=True)
os.environ["GOOGLE_GENAI_HTTP_CLIENT"] = "httpx"

from Utils.logger import get_logger
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import StrOutputParser
from langchain_core.callbacks import BaseCallbackHandler

logger = get_logger(__name__)

google_api_key = os.getenv("GEMINI_API_KEY")
openrouter_api_key = os.getenv("OPENROUTER_API_KEY")


# Logs which model is running, failing, or answering
class ModelMonitorCallback(BaseCallbackHandler):
    def __init__(self):
        self.current_provider = "Unknown"
        self.current_model = "unknown"

    def on_llm_start(self, serialized, prompts, **kwargs):
        kwargs_dict = serialized.get("kwargs", {})
        self.current_model = kwargs_dict.get("model") or kwargs_dict.get("model_name", "unknown")
        self.current_provider = (
            "OpenRouter"
            if "openrouter" in str(kwargs_dict.get("openai_api_base", ""))
            else "Google AI Studio"
        )
        logger.info(f"Trying [{self.current_provider}] -> {self.current_model}")

    def on_llm_error(self, error, **kwargs):
        short_err = str(error).splitlines()[0][:100]
        logger.warning(f"Failed [{self.current_provider}] -> {self.current_model} ({short_err})")

    def on_llm_end(self, response, **kwargs):
        meta = response.generations[0][0].message.response_metadata
        used_model = meta.get("model_name") or self.current_model
        logger.info(f"Answered by [{self.current_provider}] -> {used_model}")


class pick_llm:
    def __init__(self):
        if not google_api_key:
            logger.error("GEMINI_API_KEY is missing from your .env file.")
            raise ValueError("GEMINI_API_KEY is missing from your .env file.")
        if not openrouter_api_key:
            logger.error("OPENROUTER_API_KEY is missing from your .env file.")
            raise ValueError("OPENROUTER_API_KEY is missing from your .env file.")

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

    def pick_agentic_llm(self):
        monitor = ModelMonitorCallback()

        # 1. Google AI Studio: Gemma 4 31B (Primary)
        google_31b = ChatGoogleGenerativeAI(
            model="gemma-4-31b-it",
            google_api_key=google_api_key,
            temperature=0.2,
            max_output_tokens=1024,
            max_retries=0,
            callbacks=[monitor],
        )

        # 2. Google AI Studio: Gemma 4 26B (Fallback 1)
        google_26b = ChatGoogleGenerativeAI(
            model="gemma-4-26b-a4b-it",
            google_api_key=google_api_key,
            temperature=0.2,
            max_output_tokens=1024,
            max_retries=0,
            callbacks=[monitor],
        )

        # 3. Google AI Studio: Gemini 3.5 Flash-Lite (Fallback 2)
        google_flash_lite = ChatGoogleGenerativeAI(
            model="gemini-3.5-flash-lite",
            google_api_key=google_api_key,
            temperature=0.2,
            max_output_tokens=1024,
            max_retries=0,
            callbacks=[monitor],
        )

        # 4. OpenRouter Fallback Models (Tried in order if all Google models fail)
        openrouter_models = [
            "google/gemma-4-31b-it:free",
            "google/gemma-4-26b-a4b-it:free",
            "meta-llama/llama-3.3-70b-instruct:free",
            "openrouter/free",
        ]

        openrouter_llms = [
            self._build_openrouter_llm(model_id, monitor)
            for model_id in openrouter_models
        ]

        # Failover chain: Google 31B -> Google 26B -> Gemini 3.5 Flash-Lite -> OpenRouter list
        llm_with_fallback = google_31b.with_fallbacks(
            [google_26b, google_flash_lite, *openrouter_llms]
        )
        return llm_with_fallback | StrOutputParser()


if __name__ == "__main__":
    obj = pick_llm()
    llm_chain = obj.pick_agentic_llm()
    answer = llm_chain.invoke("Explain how RAG works in two sentences.")
    print(f"\nAnswer:\n{answer}")
