from app.db.database import SessionLocal

from app.tools.order_tools import (
    get_order,
)


def main():

    db = SessionLocal()

    try:

        result = get_order(
            db=db,
            order_id=48291,
        )

        print(result)

    finally:

        db.close()


if __name__ == "__main__":
    main()