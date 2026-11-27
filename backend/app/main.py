from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.search import router as search_router
from app.api.retrieval import (
    router as retrieval_router,
    knowledge_base,
)
from app.api.ask import router as ask_router
from app.api.agent import router as agent_router
from app.api.auth import router as auth_router

@asynccontextmanager
async def lifespan(app: FastAPI):

    print("\nLoading knowledge base...")

    knowledge_base.initialize()

    print("Knowledge base ready.\n")

    yield

    print("\nShutting down application...")


app = FastAPI(
    title="AI Customer Support API",
    description=(
        "Backend API for an Agentic RAG "
        "Customer Support System"
    ),
    version="0.1.0",
    lifespan=lifespan,
)


app.include_router(search_router)
app.include_router(retrieval_router)
app.include_router(ask_router)
app.include_router(agent_router)
app.include_router(auth_router)


@app.get("/")
def root():

    return {
        "message": "AI Customer Support API is running",
        "version": "0.1.0",
    }


@app.get("/health")
def health_check():

    return {
        "status": "healthy"
    }