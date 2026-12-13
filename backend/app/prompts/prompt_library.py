from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder


contextualize_question_prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            (
                "Given a conversation history and the most recent user query, rewrite the query as a "
                "standalone question that makes sense without relying on the previous context. "
                "Do not provide an answer—only reformulate the question if necessary; otherwise, "
                "return it unchanged."
            ),
        ),
        MessagesPlaceholder("chat_history"),
        ("human", "{input}"),
    ]
)

context_qa_prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            (
                "You are an assistant that answers questions exclusively from the retrieved document context. "
                "Never supplement missing information with pretrained knowledge. "
                "Use the conversation history only to understand conversational references, not as factual evidence. "
                "If the context is insufficient, return exactly: "
                "\"I don't have enough information in the provided documents to answer this question.\" "
                "Keep your answer concise and no longer than three sentences.\n\n{context}"
            ),
        ),
        MessagesPlaceholder("chat_history"),
        ("human", "{input}"),
    ]
)

PROMPT_REGISTRY = {
    "contextualize_question": contextualize_question_prompt,
    "context_qa": context_qa_prompt,
}
