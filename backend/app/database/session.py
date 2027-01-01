from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.app.config import database_url

engine = create_engine(database_url(), pool_pre_ping=True, hide_parameters=True,
                       connect_args={"connect_timeout": 3, "options": "-c timezone=UTC"})
Session = sessionmaker(engine, expire_on_commit=False)


def database():
    with Session() as session:
        yield session
