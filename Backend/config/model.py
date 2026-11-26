import logging
import os
from typing import Any, AsyncIterator, Dict, Iterator, List, Optional, Union
from dotenv import load_dotenv
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

load_dotenv()
logger = logging.getLogger(__name__)

# Curated list of popular free models available on OpenRouter
FREE_OPENROUTER_MODELS = [
    "google/gemini-2.0-flash-exp:free",
    "meta-llama/llama-3.3-70b-instruct:free",
    "meta-llama/llama-3.1-8b-instruct:free",
    "qwen/qwen-2.5-72b-instruct:free",
    "deepseek/deepseek-r1:free",
    "deepseek/deepseek-chat:free",
    "mistralai/mistral-7b-instruct:free",
    "microsoft/phi-3-mini-128k-instruct:free",
]


class OpenRouterClient:
    """LangChain OpenRouter LLM client to access free and frontier models.

    Configures LangChain ChatOpenAI to communicate with OpenRouter's OpenAI-compatible
    API (https://openrouter.ai/api/v1), forwarding required headers (HTTP-Referer, X-Title)
    and supporting both streaming and standard invocation.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        model_name: Optional[str] = None,
        base_url: Optional[str] = None,
        site_url: Optional[str] = None,
        app_name: Optional[str] = None,
    ):
        self.api_key = api_key or os.getenv("OPENROUTER_API_KEY", "")
        self.model_name = (
            model_name
            or os.getenv("OPENROUTER_MODEL_NAME", "google/gemini-2.0-flash-exp:free")
        )
        self.base_url = (
            base_url
            or os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
        )
        self.site_url = (
            site_url
            or os.getenv("OPENROUTER_SITE_URL", "http://localhost:8000")
        )
        self.app_name = (
            app_name
            or os.getenv("OPENROUTER_APP_NAME", "Minor Project Backend")
        )

    def is_configured(self) -> bool:
        """Check if a real OpenRouter API key is configured."""
        return bool(
            self.api_key
            and self.api_key.strip()
            and self.api_key != "your_openrouter_api_key_here"
        )

    def get_headers(self) -> Dict[str, str]:
        """Headers required by OpenRouter for ranking and attribution."""
        return {
            "HTTP-Referer": self.site_url,
            "X-Title": self.app_name,
        }

    def get_llm(
        self,
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        streaming: bool = False,
        **kwargs: Any,
    ) -> ChatOpenAI:
        """Return a configured LangChain ChatOpenAI instance for OpenRouter.

        Args:
            model: Optional model identifier (defaults to OPENROUTER_MODEL_NAME).
            temperature: Sampling temperature (0.0 to 2.0).
            max_tokens: Optional token generation limit.
            streaming: Whether to stream tokens.
            **kwargs: Additional parameters forwarded to ChatOpenAI.

        Returns:
            ChatOpenAI configured with OpenRouter base URL and headers.
        """
        chosen_model = model or self.model_name
        effective_key = self.api_key if self.api_key else "dummy_openrouter_key"

        llm_kwargs: Dict[str, Any] = {
            "model": chosen_model,
            "openai_api_key": effective_key,
            "openai_api_base": self.base_url,
            "temperature": temperature,
            "streaming": streaming,
            "default_headers": self.get_headers(),
            **kwargs,
        }

        if max_tokens is not None:
            llm_kwargs["max_tokens"] = max_tokens

        return ChatOpenAI(**llm_kwargs)

    def _format_messages(
        self, prompt_or_messages: Union[str, List[Union[BaseMessage, Dict[str, str]]]]
    ) -> List[BaseMessage]:
        """Convert a prompt string or dict list into LangChain BaseMessage objects."""
        if isinstance(prompt_or_messages, str):
            return [HumanMessage(content=prompt_or_messages)]

        messages: List[BaseMessage] = []
        for msg in prompt_or_messages:
            if isinstance(msg, BaseMessage):
                messages.append(msg)
            elif isinstance(msg, dict):
                role = msg.get("role", "user").lower()
                content = msg.get("content", "")
                if role == "system":
                    messages.append(SystemMessage(content=content))
                elif role in ("assistant", "ai"):
                    messages.append(AIMessage(content=content))
                else:
                    messages.append(HumanMessage(content=content))
        return messages

    def invoke(
        self,
        prompt_or_messages: Union[str, List[Union[BaseMessage, Dict[str, str]]]],
        model: Optional[str] = None,
        temperature: float = 0.7,
        **kwargs: Any,
    ) -> str:
        """Invoke the OpenRouter model and return the generated text response."""
        if not self.is_configured():
            logger.warning(
                "OpenRouter API key not configured. Returning fallback mock response."
            )
            return (
                f"[OpenRouter Mock] Prompt received using model '{model or self.model_name}'. "
                "Set OPENROUTER_API_KEY in .env to connect to live OpenRouter models."
            )

        messages = self._format_messages(prompt_or_messages)
        llm = self.get_llm(model=model, temperature=temperature, **kwargs)
        try:
            response = llm.invoke(messages)
            return str(response.content)
        except Exception as e:
            logger.error(f"OpenRouter invocation failed: {e}")
            raise

    async def ainvoke(
        self,
        prompt_or_messages: Union[str, List[Union[BaseMessage, Dict[str, str]]]],
        model: Optional[str] = None,
        temperature: float = 0.7,
        **kwargs: Any,
    ) -> str:
        """Asynchronously invoke the OpenRouter model."""
        if not self.is_configured():
            return (
                f"[OpenRouter Mock Async] Prompt received for model '{model or self.model_name}'."
            )

        messages = self._format_messages(prompt_or_messages)
        llm = self.get_llm(model=model, temperature=temperature, **kwargs)
        response = await llm.ainvoke(messages)
        return str(response.content)

    def stream(
        self,
        prompt_or_messages: Union[str, List[Union[BaseMessage, Dict[str, str]]]],
        model: Optional[str] = None,
        temperature: float = 0.7,
        **kwargs: Any,
    ) -> Iterator[str]:
        """Stream chunks from the OpenRouter model."""
        if not self.is_configured():
            yield f"[OpenRouter Mock Stream] Model: {model or self.model_name}"
            return

        messages = self._format_messages(prompt_or_messages)
        llm = self.get_llm(model=model, temperature=temperature, streaming=True, **kwargs)
        for chunk in llm.stream(messages):
            yield str(chunk.content)

    def list_free_models(self) -> List[str]:
        """List commonly used free models on OpenRouter."""
        return list(FREE_OPENROUTER_MODELS)


# Singleton instance
openrouter_client = OpenRouterClient()
get_llm = openrouter_client.get_llm
get_openrouter_llm = openrouter_client.get_llm
