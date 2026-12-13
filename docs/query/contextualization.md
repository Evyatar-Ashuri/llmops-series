# Question Contextualization

[Back to overview](README.md)

A follow-up question may depend on previous turns. The contextualization prompt uses conversation history and the latest user input to formulate a standalone retrieval query. This stage is intended to rewrite the question, not answer it.

```mermaid
flowchart TD
    H[Conversation history] --> L[Mistral - contextualization prompt]
    U[Latest user question] --> L
    L --> S[Standalone retrieval query]
    S --> E[Embedding and retrieval]
```

## Illustrative example

- Initial question: What is Redis?
- Follow-up: How does it persist data?
- Possible rewrite: How does Redis persist data?

The rewritten query is used for retrieval. The original question and conversation history remain inputs to answer generation. Rewriting adds model latency and can introduce semantic drift. The example is illustrative, not a captured runtime trace.
