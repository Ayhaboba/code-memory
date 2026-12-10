from ...application.ports import (
    UnitOfWork,
)


class SQLiteUnitOfWork(UnitOfWork):
    def __init__(self, connection):
        self.connection = connection

    def __enter__(self):
        self.connection.execute("BEGIN IMMEDIATE")
        return self

    def __exit__(self, exc_type, exc, traceback):
        self.connection.rollback() if exc_type else self.connection.commit()
