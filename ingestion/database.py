from functools import lru_cache
import os

from dotenv import load_dotenv
from sqlalchemy import Engine, create_engine

load_dotenv()


@lru_cache
def get_engine() -> Engine:
    database_url = os.getenv("DATABASE_URL")

    if not database_url:
        raise RuntimeError(
            "DATABASE_URL mangler. "
            "Opprett en .env-fil basert på .env.example."
        )

    return create_engine(
        database_url,
        pool_pre_ping=True,
    )