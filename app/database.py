import psycopg

from pgvector.psycopg import register_vector

from app.config import settings


def get_connection():

    conn = psycopg.connect(
        settings.database_url,
        connect_timeout=5,
    )

    try:
        register_vector(conn)
        return conn

    except Exception:
        conn.close()
        raise