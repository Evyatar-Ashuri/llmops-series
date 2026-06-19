from app.core.exceptions import DocumentPortalException
from app.core.logging import get_logger
from app.utils.config_loader import load_config

from langchain_ollama import OllamaEmbeddings, ChatOllama

log = get_logger(__name__)


class ModelLoader:
    def __init__(self) -> None:
        self.config = load_config()

    def load_embeddings(self):
        try:
            embedding_cfg = self.config.get("embedding_model", {})
            provider = embedding_cfg.get("provider")
            model_name = embedding_cfg.get("model_name")
            base_url = embedding_cfg.get("base_url", "http://localhost:11434")

            if not provider or not model_name:
                raise ValueError(
                    "Missing embedding_model.provider or embedding_model.model_name in config"
                )

            if provider != "ollama":
                raise ValueError(f"Unsupported embedding provider: {provider}")

            log.info("Loading Ollama embeddings | model=%s", model_name)

            return OllamaEmbeddings(
                model=model_name,
                base_url=base_url,
            )

        except Exception as exc:
            raise DocumentPortalException("Failed to load embeddings", exc) from exc

    def load_llm(self):
        try:
            llm_cfg = self.config.get("llm", {})

            provider = llm_cfg.get("provider")
            model_name = llm_cfg.get("model_name")
            temperature = llm_cfg.get("temperature", 0)
            base_url = llm_cfg.get("base_url", "http://localhost:11434")

            if not provider or not model_name:
                raise ValueError("Missing llm.provider or llm.model_name in config")

            if provider != "ollama":
                raise ValueError(f"Unsupported LLM provider: {provider}")

            log.info("Loading Ollama LLM | model=%s", model_name)

            return ChatOllama(
                model=model_name,
                base_url=base_url,
                temperature=temperature,
            )

        except Exception as exc:
            raise DocumentPortalException("Failed to load LLM", exc) from exc


model_loader = ModelLoader()
