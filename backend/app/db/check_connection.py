from sqlalchemy import text

from app.db.session import engine


def main():
    with engine.connect() as connection:
        result = connection.execute(
            text("SELECT current_database(), version()")
        )
        database_name, version = result.one()

        print(f"Connexion réussie à la base : {database_name}")
        print(f"Version PostgreSQL : {version}")


if __name__ == "__main__":
    main()
