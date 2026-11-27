from datetime import datetime, timedelta

from app.db.database import SessionLocal
from app.db.models import Customer, Order
from app.services.auth_service import hash_password


def main():

    db = SessionLocal()

    try:

        customer1 = Customer(
            name="Ahmed Ben Ali",
            email="ahmed@example.com",
            password_hash=hash_password("password123"),
        )

        customer2 = Customer(
            name="Sarah Martin",
            email="sarah@example.com",
            password_hash=hash_password("password456"),
        )
    
        db.add_all([
            customer1,
            customer2,
        ])

        db.flush()

        now = datetime.utcnow()

        orders = [

            # ---------------------------------------------------------
            # Order 48291
            # Delivered damaged
            # Damage reported within 7 days
            # Return requested
            # Return received
            # Inspection approved
            # => Eligible for refund
            # ---------------------------------------------------------

            Order(
                id=48291,
                customer_id=customer1.id,
                product_name="Sony WH-1000XM5",
                amount=349.99,
                status="delivered",
                shipping_status="delivered",
                tracking_number="TRK48291",
                order_date=now - timedelta(days=15),

                delivery_date=now - timedelta(days=10),
                damage_reported_at=now - timedelta(days=8),
                return_requested_at=now - timedelta(days=7),
                return_received_at=now - timedelta(days=3),
                inspection_status="approved",
            ),

            # ---------------------------------------------------------
            # Order 48292
            # Currently in transit
            # No return/refund information
            # ---------------------------------------------------------

            Order(
                id=48292,
                customer_id=customer1.id,
                product_name="Apple AirPods Pro",
                amount=249.99,
                status="shipped",
                shipping_status="in_transit",
                tracking_number="TRK48292",
                order_date=now - timedelta(days=3),

                delivery_date=None,
                damage_reported_at=None,
                return_requested_at=None,
                return_received_at=None,
                inspection_status=None,
            ),

            # ---------------------------------------------------------
            # Order 48293
            # Still processing
            # No delivery / return information
            # ---------------------------------------------------------

            Order(
                id=48293,
                customer_id=customer2.id,
                product_name="Samsung Galaxy Watch",
                amount=299.99,
                status="processing",
                shipping_status="preparing",
                tracking_number=None,
                order_date=now - timedelta(days=1),

                delivery_date=None,
                damage_reported_at=None,
                return_requested_at=None,
                return_received_at=None,
                inspection_status=None,
            ),
        ]

        db.add_all(orders)

        db.commit()

        print("ShopAI database seeded successfully.")

    except Exception:

        db.rollback()
        raise

    finally:

        db.close()


if __name__ == "__main__":
    main()