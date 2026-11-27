from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.api.retrieval import knowledge_base
from app.services.agent_service import AgentService
from app.services.conversation_store import ConversationStore
from app.tools.tool_registry import ToolRegistry
from fastapi import APIRouter, Depends
from app.api.dependencies import get_current_customer_id


router = APIRouter(
    prefix="/agent",
    tags=["Agent"],
)


# ---------------------------------------------------------
# Shared services
# ---------------------------------------------------------

tool_registry = ToolRegistry(
    knowledge_base=knowledge_base
)

conversation_store = ConversationStore()

agent_service = AgentService(
    tool_registry=tool_registry,
    conversation_store=conversation_store,
)


# ---------------------------------------------------------
# Request model
# ---------------------------------------------------------

class AgentRequest(BaseModel):
    conversation_id: str = Field(
        min_length=1,
        max_length=100,
    )

    message: str = Field(
        min_length=2,
        max_length=2000,
    )


# ---------------------------------------------------------
# Endpoint
# ---------------------------------------------------------

@router.post("")
def agent(
    request: AgentRequest,
    customer_id: int = Depends(
        get_current_customer_id
    ),
):
    return agent_service.run(
        conversation_id=request.conversation_id,
        user_message=request.message,
        customer_id=customer_id,
    )