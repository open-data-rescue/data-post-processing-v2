"""Database initialization."""

# from sqlalchemy import SQLAlchemy
from sqlalchemy import create_engine

# from sqlalchemy import URL
from data_post_processing.config import settings


def db_url():
    return "mysql+pymysql://{0}:{1}@{2}:{3}/{4}".format(
        settings.db_user,
        settings.db_password,
        settings.db_host,
        settings.db_port,
        settings.db_database,
    )


def connect():
    engine = create_engine(db_url())

    return engine
    # return (mydb, mydb.cursor(), engine)


db = connect()
