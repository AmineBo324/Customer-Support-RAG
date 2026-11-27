from app.api.retrieval import knowledge_base
from app.tools.tool_registry import ToolRegistry


def main():

    print("Initializing knowledge base...")

    knowledge_base.initialize()

    registry = ToolRegistry(
        knowledge_base=knowledge_base
    )

    print("\n--- TEST GET ORDER ---")

    result = registry.execute(
        tool_name="get_order",
        arguments={
            "order_id": 48291
        }
    )

    print(result)

    print("\n--- TEST TRACK SHIPMENT ---")

    result = registry.execute(
        tool_name="track_shipment",
        arguments={
            "order_id": 48292
        }
    )

    print(result)

    print("\n--- TEST REFUND ---")

    result = registry.execute(
        tool_name="calculate_refund",
        arguments={
            "order_id": 48291,
            "eligible": True,
            "refund_percentage": 100
        }
    )

    print(result)

    print("\n--- TEST KNOWLEDGE BASE ---")

    result = registry.execute(
        tool_name="search_knowledge_base",
        arguments={
            "query": "What is the return period?"
        }
    )

    print(result)


if __name__ == "__main__":
    main()