from app.db.database import SessionLocal

from app.tools.order_tools import (
    track_shipment,
)


def main():

    db = SessionLocal()

    try:

        result = track_shipment(
            db=db,
            order_id=48293,
        )

        print(result)

    finally:

        db.close()


if __name__ == "__main__":
    main()