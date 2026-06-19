from langchain_core.documents import Document


def format_docs(docs: list[Document]) -> str:
    return "\n\n".join(getattr(doc, "page_content", str(doc)) for doc in docs)
