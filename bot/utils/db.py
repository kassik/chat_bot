import aiomysql
from contextlib import asynccontextmanager
from ..utils.settings import settings


MYSQL_DSN = dict(
    host=settings.MYSQL_HOST,
    port=settings.MYSQL_PORT,
    user=settings.MYSQL_USER,
    password=settings.MYSQL_PASSWORD,
    db=settings.MYSQL_DB,
    autocommit=True,
)


@asynccontextmanager
async def mysql():
    """
    Асинхронный контекстный менеджер соединения MySQL.
    Пример:
        async with mysql() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute("SELECT 1")
    """
    conn = await aiomysql.connect(**MYSQL_DSN)
    try:
        yield conn
    finally:
        conn.close()
