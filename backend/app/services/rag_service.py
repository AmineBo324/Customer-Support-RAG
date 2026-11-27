from app.services.knowledge_base import (
    KnowledgeBase,
)

from app.services.context_builder import (
    ContextBuilder,
)

from app.services.llm_service import (
    LLMService,
)

from app.services.rag_prompt import (
    SYSTEM_PROMPT,
    build_user_prompt,
)


class RAGService:
    """
    Retrieval-Augmented Generation service.

    Pipeline:

        User Query
             ↓
        Knowledge Base
             ↓
        Hybrid Retrieval
             ↓
        Context Builder
             ↓
        Grounded Prompt
             ↓
        Ollama LLM
             ↓
        Answer + Sources
    """

    def __init__(
        self,
        knowledge_base: KnowledgeBase,
    ):
        self.knowledge_base = (
            knowledge_base
        )

        self.context_builder = (
            ContextBuilder()
        )

        self.llm = LLMService()

    def answer(
        self,
        query: str,
        top_k: int = 5,
        category: str | None = None,
    ):
        """
        Retrieve relevant documents and
        generate a grounded answer using Ollama.
        """

        if not self.knowledge_base.initialized:
            raise RuntimeError(
                "Knowledge base has not been initialized."
            )

        # --------------------------------------------------
        # 1. Retrieve relevant documents
        # --------------------------------------------------

        results = self.knowledge_base.search(
            query=query,
            top_k=top_k,
            category=category,
        )

        # --------------------------------------------------
        # 2. Build LLM context
        # --------------------------------------------------

        context = self.context_builder.build(
            results
        )

        # --------------------------------------------------
        # 3. Build grounded prompt
        # --------------------------------------------------

        user_prompt = build_user_prompt(
            query=query,
            context=context,
        )

        # --------------------------------------------------
        # 4. Generate answer with Ollama
        # --------------------------------------------------

        answer = self.llm.generate(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=user_prompt,
        )

        # --------------------------------------------------
        # 5. Prepare source information
        # --------------------------------------------------

        sources = []

        for result in results:

            metadata = result.get(
                "metadata",
                {},
            )

            sources.append({
                "source": metadata.get(
                    "source"
                ),
                "section": metadata.get(
                    "section"
                ),
                "chunk_id": metadata.get(
                    "chunk_id"
                ),
                "rerank_score": result.get(
                    "rerank_score"
                ),
            })

        # --------------------------------------------------
        # 6. Return final RAG response
        # --------------------------------------------------

        return {
            "answer": answer,
            "sources": sources,
            "retrieved_documents": len(
                results
            ),
        }