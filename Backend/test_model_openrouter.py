import sys
from pathlib import Path

# Add Backend to sys.path
backend_path = Path(__file__).resolve().parent
sys.path.insert(0, str(backend_path))

from config.model import (
    FREE_OPENROUTER_MODELS,
    OpenRouterClient,
    get_llm,
    get_openrouter_llm,
    openrouter_client,
)
from langchain_openai import ChatOpenAI


def main():
    print("=== 1. Testing OpenRouter Configuration & Client ===")
    print(f"Default model configured: {openrouter_client.model_name}")
    print(f"Base URL: {openrouter_client.base_url}")
    print(f"Headers: {openrouter_client.get_headers()}")
    assert openrouter_client.base_url == "https://openrouter.ai/api/v1"
    assert "google/gemini-2.0-flash-exp:free" in openrouter_client.model_name

    print("\n=== 2. Testing Free OpenRouter Models List ===")
    free_models = openrouter_client.list_free_models()
    print(f"Available free models count: {len(free_models)}")
    for m in free_models:
        print(f"  - {m}")
    assert len(free_models) >= 5
    assert "google/gemini-2.0-flash-exp:free" in free_models
    assert "meta-llama/llama-3.3-70b-instruct:free" in free_models
    assert "deepseek/deepseek-r1:free" in free_models

    print("\n=== 3. Testing LangChain ChatOpenAI Instantiation ===")
    llm = get_llm(temperature=0.3)
    print(f"Instantiated LangChain LLM: {type(llm).__name__}")
    assert isinstance(llm, ChatOpenAI)
    print(f"LLM model_name: {llm.model_name}")
    print(f"LLM openai_api_base: {llm.openai_api_base}")
    print(f"LLM temperature: {llm.temperature}")
    assert llm.model_name == "google/gemini-2.0-flash-exp:free"
    assert "openrouter.ai" in str(llm.openai_api_base)
    assert llm.temperature == 0.3

    print("\n=== 4. Testing Custom Free Model Override ===")
    custom_model = "meta-llama/llama-3.3-70b-instruct:free"
    custom_llm = get_openrouter_llm(model=custom_model, temperature=0.1)
    print(f"Custom LLM model_name: {custom_llm.model_name}")
    assert custom_llm.model_name == custom_model
    assert custom_llm.temperature == 0.1

    print("\n=== 5. Testing Invocations & Fallback Handling ===")
    prompt = "Explain quantum computing in one short sentence."
    response = openrouter_client.invoke(prompt)
    print(f"Prompt: '{prompt}'")
    print(f"Response: {response}")
    assert isinstance(response, str)
    assert len(response) > 0

    print("\n=== 6. Testing Streaming Generator ===")
    chunks = list(openrouter_client.stream("Hello from streaming test!"))
    print(f"Stream chunks received: {len(chunks)}")
    streamed_text = "".join(chunks)
    print(f"Streamed output: {streamed_text}")
    assert len(streamed_text) > 0

    print("\n=== ALL OPENROUTER LANGCHAIN CLIENT CHECKS PASSED! ===")


if __name__ == "__main__":
    main()
