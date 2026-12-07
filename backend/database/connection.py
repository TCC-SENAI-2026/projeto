"""Pool criado apenas na primeira consulta; iniciar o Flask não conecta ao banco."""

from contextlib import contextmanager
from threading import Lock
from time import monotonic, sleep

from flask import current_app, has_request_context, request
from mysql.connector import InterfaceError, PoolError
from mysql.connector.pooling import MySQLConnectionPool


def init_db(app):
    """Cada aplicação possui seu pool e lock, inclusive nas instâncias de teste."""
    app.extensions['database'] = {'pool': None, 'lock': Lock()}


def open_connection():
    """Obtém conexão do pool. close() a devolve ao pool para reutilização."""
    state = current_app.extensions['database']
    with state['lock']:
        if state['pool'] is None:
            config = current_app.config
            if not config['DB_USER'] or config['DB_PASSWORD'] is None:
                raise InterfaceError('Configure DB_USER e DB_PASSWORD no ambiente local.')
            state['pool'] = MySQLConnectionPool(
                pool_name='ethreads',
                pool_size=config['DB_POOL_SIZE'],
                pool_reset_session=True,
                host=config['DB_HOST'],
                port=config['DB_PORT'],
                user=config['DB_USER'],
                password=config['DB_PASSWORD'],
                database=config['DB_NAME'],
                connection_timeout=config['DB_CONNECT_TIMEOUT'],
                charset='utf8mb4',
                autocommit=False,
            )
        pool = state['pool']

    # As miniaturas chegam em paralelo, inclusive nas consultas de sessão.
    # Aguarda fora do lock para que outras requisições possam devolver conexões.
    if not has_request_context() or request.endpoint != 'estoque.servir_imagem_estoque':
        return pool.get_connection()

    prazo = monotonic() + 1
    while True:
        try:
            return pool.get_connection()
        except PoolError:
            restante = prazo - monotonic()
            if restante <= 0:
                raise
            sleep(min(0.02, restante))


@contextmanager
def db_cursor(*, commit=False):
    """Entrega campos nomeados e fecha recursos mesmo quando a consulta falha.

    Leituras encerram a transação com rollback. Escritas só confirmam quando
    todo o bloco termina sem erro e o chamador optou por commit=True.
    """
    connection = open_connection()
    cursor = None
    try:
        cursor = connection.cursor(dictionary=True, buffered=True)
        yield cursor
        if commit:
            connection.commit()
        else:
            connection.rollback()
    except Exception:
        connection.rollback()
        raise
    finally:
        try:
            if cursor is not None:
                cursor.close()
        finally:
            connection.close()
