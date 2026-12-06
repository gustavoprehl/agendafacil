from collections.abc import Callable
from functools import wraps

from sqlalchemy.exc import SQLAlchemyError

from agendafacil.domain.exceptions import PersistenceError


def translate_db_errors[**P, R](func: Callable[P, R]) -> Callable[P, R]:
    """Turn any SQLAlchemy failure into the domain-level ``PersistenceError``."""

    @wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        try:
            return func(*args, **kwargs)
        except SQLAlchemyError as exc:
            raise PersistenceError() from exc

    return wrapper
