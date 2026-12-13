# Semantic Retrieval and MMR

[Back to overview](README.md)

The standalone retrieval query is embedded using the same embedding model family used for indexing. Qdrant searches the shared document_chunks collection with a metadata.session_id filter. The application verifies session ownership before retrieval; the filter is logical isolation, not physical tenant partitioning.

```mermaid
flowchart TD
    A[Standalone question] --> B[Ollama - query embedding]
    B --> C[Qdrant - session-filtered candidates]
    C --> D[MMR selection]
    D --> E[Selected document chunks]
    E --> F[Format context]
```

Documented defaults: `k=10`, `fetch_k=20`, `lambda_mult=0.5`, cosine similarity. MMR balances relevance to the query with diversity among selected chunks. Candidate retrieval and MMR selection are conceptually separate; the diagram does not imply MMR executes inside the Qdrant server.

MMR score for a candidate balances query similarity against maximum similarity to already selected chunks. Higher lambda favors relevance; lower lambda favors diversity. More candidates can improve coverage at additional cost. These settings do not guarantee that the correct passage is retrieved.
