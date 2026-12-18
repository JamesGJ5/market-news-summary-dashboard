import os

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

load_dotenv()

database_url = make_url(os.environ["DATABASE_ADMIN_URL"])
database_url = database_url.set(drivername="postgresql+psycopg")

engine = create_engine(database_url)

with engine.connect() as connection:
    result = connection.execute(text("SELECT version()"))
    print(result.scalar())

engine.dispose()