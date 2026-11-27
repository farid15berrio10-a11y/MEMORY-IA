"""Quick smoke test for live Gemini API (chat + embeddings + structured output)."""

from app.config import get_settings
from app.llm import GeminiLLMProvider


def main() -> None:
    settings = get_settings()
    if not settings.gemini_api_key.strip():
        raise SystemExit("ERROR: GEMINI_API_KEY está vacía en backend/.env")

    provider = GeminiLLMProvider(
        api_key=settings.gemini_api_key.strip(),
        model=settings.gemini_model,
        embedding_model=settings.gemini_embedding_model,
    )
    vec = provider.embed("Vivo en Madrid")
    facts = provider.extract_facts("Me mudé a Barcelona y trabajo en Empresa B.")
    print(f"Embedding OK (model={provider.embedding_model}, dim={len(vec)})")
    print(f"Structured extraction OK: {[f.fact_text for f in facts]}")


if __name__ == "__main__":
    main()
