from sqlalchemy import create_engine, text

from tech_support.infrastructure.settings import settings

engine = create_engine(settings.database_url)

try:
    with engine.connect() as connection:
        result = connection.execute(text("""
                SELECT table_schema, table_name
                FROM information_schema.tables
                WHERE table_schema = 'technical_support'
                ORDER BY table_name
            """))

        print("Tables in technical_support:")

        for row in result:
            print(row)

finally:
    engine.dispose()
