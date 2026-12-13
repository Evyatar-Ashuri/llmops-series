# Conversation History

[Back to overview](README.md)

Redis provides a low-latency history cache. PostgreSQL stores durable chat messages. On a cache miss, the service loads the latest 100 messages from PostgreSQL and hydrates Redis. Stored roles are converted into LangChain HumanMessage and AIMessage objects.

```mermaid
flowchart TD
    A[Authorized session] --> B[Read Redis history]
    B --> C{Cache hit?}
    C -->|Yes| F[Convert roles to LangChain messages]
    C -->|No| D[Load latest 100 PostgreSQL messages]
    D --> E[Hydrate Redis]
    E --> F
    F --> G[Contextualization and QA]
```

The documented Redis TTL is 24 hours. The 100-message recovery limit is not a token budget. Cache loss before background persistence completes can lose recent turns; concurrent requests can observe different history snapshots.
