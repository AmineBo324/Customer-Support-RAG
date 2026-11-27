from app.db.database import SessionLocal
from app.tools.order_tools import check_return_eligibility


def main():
    db = SessionLocal()

    try:
        result = check_return_eligibility(
            db=db,
            order_id=48293,
            customer_id=2,
        )

        print(result)

    finally:
        db.close()


if __name__ == "__main__":
    main()