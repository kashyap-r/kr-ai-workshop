This is the starting point for thi 

                    RAG PLATFORM
                         │
             ┌───────────┴───────────┐
             │                       │
          Python                 TypeScript
             │                       │
     AI/RAG internals          Application layer
             │                       │
      ┌──────┼──────┐          ┌─────┼─────┐
      │      │      │          │     │     │
   Parsing Embed Retrieval    API Streaming Auth
      │      │      │          │     │     │
      └──────┴──────┘          └─────┴─────┘
             │                       │
             └───────────┬───────────┘
                         │
                    Shared contracts
                    & architecture


0. Document Sourcing


1. Document Parsing 

                         Raw Corpus
                             │
                             ▼
                    FilesystemConnector
                             │
                             ▼
                      SourceDocument
                       │           │
                       │           └── metadata
                       ▼
                     Parser
                            │
                            ▼
                     ParsedDocument
                     │           │
                     │           ├── metadata
                     │           │
                     ▼           ▼
              parsed/*.txt   JSONL registry
                     │
                     │
                     └──────┐
                            ▼
                     structured logging
                            │
                            ▼
                     logs/ingestion.log
                            │
                            ▼
                         Chunking