from app.db.database import SessionLocal
from app.tools.order_tools import calculate_refund


def main():
    db = SessionLocal()

    try:
        result = calculate_refund(
            db=db,
            order_id=48291,
            eligible=True,
            refund_percentage=50,
        )

        print(result)

    finally:
        db.close()


if __name__ == "__main__":
    main()