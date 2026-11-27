from app.db.database import engine, Base
from app.db.models import Customer, Order


def main():

    print("Creating ShopAI database tables...")

    Base.metadata.create_all(
        bind=engine
    )

    print("Database tables created.")


if __name__ == "__main__":
    main()