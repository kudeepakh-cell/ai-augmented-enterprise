# Appendix B: Complete Code Examples

Full working implementation of the AI-augmented product platform from the book.

## Structure

```
appendix-b-code-examples/
├── app/
│   ├── ai/
│   │   └── basic_handler.py     # Core AI skill invocation with caching
│   ├── api/
│   │   └── products.py          # FastAPI endpoint with AI integration
│   └── db/
│       └── schema.sql           # Database schema
├── tests/
│   └── test_ai_skills.py        # Comprehensive test suite
└── docker/
    └── docker-compose.yml       # Local development stack
```

## Running Locally

```bash
docker-compose -f docker/docker-compose.yml up -d
uvicorn app.api.products:app --reload
```
