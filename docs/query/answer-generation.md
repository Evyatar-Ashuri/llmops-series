# Answer Generation

[Back to overview](README.md)

Retrieved chunk text is joined into a context string. The QA prompt combines that context, the original user question, and conversation history. Mistral generates the final answer through Ollama.

```mermaid
flowchart TD
    C[Retrieved chunk text] --> P[QA prompt]
    H[Conversation history] --> P
    U[Original user question] --> P
    P --> L[Mistral via Ollama]
    L --> V[Validate answer]
    V --> A[Answer string]
```

The documented prompt instructs the model to answer from retrieved information, say `I don't know.` when context is insufficient, and use at most three sentences. The answer validator requires a non-empty string of at most 4,096 characters. Prompt instructions are not a guarantee of factual grounding or a security boundary. The current design returns a complete answer rather than token streaming.
