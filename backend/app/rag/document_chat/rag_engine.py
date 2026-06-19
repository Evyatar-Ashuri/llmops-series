from langchain_core.messages import BaseMessage
from langchain_core.prompts import ChatPromptTemplate
from pydantic import ValidationError

from app.api.schemas.chat import ChatAnswer, PromptType
from app.core.exceptions import DocumentPortalException
from app.core.logging import GLOBAL_LOGGER as log
from app.core.model_loader import ModelLoader
from app.prompts.prompt_library import PROMPT_REGISTRY
from app.rag.document_chat.chain_builder import ConversationalChainBuilder
from app.repositories.qdrant_repository import qdrant_repository


class ConversationalRAG:
    def __init__(self, session_id: str, retriever=None):
        self.session_id = session_id
        self.model_loader = ModelLoader()
        self.llm = self._load_llm()

        self.contextualize_prompt: ChatPromptTemplate = PROMPT_REGISTRY[
            PromptType.CONTEXTUALIZE_QUESTION.value
        ]
        self.qa_prompt: ChatPromptTemplate = PROMPT_REGISTRY[
            PromptType.CONTEXT_QA.value
        ]

        self.retriever = retriever
        self.chain = None

        self.chain_builder = ConversationalChainBuilder(
            llm=self.llm,
            contextualize_prompt=self.contextualize_prompt,
            qa_prompt=self.qa_prompt,
        )

        if self.retriever is not None:
            self._build_lcel_chain()

    def load_retriever(self):
        try:
            if not self.session_id:
                raise ValueError("session_id is required to load retriever")

            self.retriever = qdrant_repository.get_retriever(session_id=self.session_id)
            self._build_lcel_chain()
            return self.retriever

        except Exception as exc:
            raise DocumentPortalException(
                "Loading error in ConversationalRAG", exc
            ) from exc

    def invoke(
        self,
        user_input: str,
        chat_history: list[BaseMessage] | None = None,
    ) -> str:
        try:
            if self.chain is None:
                raise DocumentPortalException(
                    "RAG chain not initialized. Call load_retriever() before invoke()."
                )

            payload = {
                "input": user_input,
                "chat_history": chat_history or [],
            }

            answer = self.chain.invoke(payload)

            if not answer:
                return "no answer generated."

            try:
                validated = ChatAnswer(answer=str(answer))
                return validated.answer
            except ValidationError as exc:
                raise DocumentPortalException("Invalid chat answer", exc) from exc

        except Exception as exc:
            raise DocumentPortalException(
                "Invocation error in ConversationalRAG", exc
            ) from exc

    def _load_llm(self):
        llm = self.model_loader.load_llm()
        if not llm:
            raise DocumentPortalException("LLM could not be loaded")
        return llm

    def _build_lcel_chain(self):
        self.chain = self.chain_builder.build(self.retriever)
        log.info("LCEL graph built successfully | session_id=%s", self.session_id)
