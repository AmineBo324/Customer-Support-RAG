from app.db.database import SessionLocal
from app.tools.order_tools import list_my_orders


def main():
    db = SessionLocal()

    try:
        result = list_my_orders(
            db=db,
            customer_id=1,
        )

        print(result)

    finally:
        db.close()


if __name__ == "__main__":
    main()