from operator import itemgetter

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from app.core.exceptions import DocumentPortalException
from app.rag.document_chat.context_formatter import format_docs


class ConversationalChainBuilder:
    def __init__(
        self,
        llm,
        contextualize_prompt: ChatPromptTemplate,
        qa_prompt: ChatPromptTemplate,
    ):
        self.llm = llm
        self.contextualize_prompt = contextualize_prompt
        self.qa_prompt = qa_prompt

    def build(self, retriever):
        if retriever is None:
            raise DocumentPortalException("No retriever set before building chain")

        question_rewriter = (
            {
                "input": itemgetter("input"),
                "chat_history": itemgetter("chat_history"),
            }
            | self.contextualize_prompt
            | self.llm
            | StrOutputParser()
        )

        retrieve_docs = question_rewriter | retriever | format_docs

        chain = (
            {
                "context": retrieve_docs,
                "input": itemgetter("input"),
                "chat_history": itemgetter("chat_history"),
            }
            | self.qa_prompt
            | self.llm
            | StrOutputParser()
        )

        return chain
