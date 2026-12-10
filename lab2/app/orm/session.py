"""Engine і фабрика сесій SQLAlchemy.

Один Engine на процес: з'єднання беруться з пулу, тому відкривати
нове з'єднання на кожну операцію не потрібно.
"""
from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

import config

# Драйвер psycopg 3 - той самий, що й у SQL-версії РГР.
engine = create_engine(
    config.sqlalchemy_url(),
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=5,
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False,
    class_=Session,
)


@contextmanager
def session_scope() -> Iterator[Session]:
    """Сесія з автоматичним commit()/rollback() і закриттям.

    commit() виконується лише тоді, коли блок відпрацював без винятку;
    будь-який виняток (зокрема порушення обмеження БД) приводить до
    rollback(), тому часткових змін у базі не залишається.
    """
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
