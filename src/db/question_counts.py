from datetime import datetime

from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from src.db.models import QuestionCountRow


def add_question(session: Session, key: str, window_start: datetime) -> int:
    """Count one question, and return the total for this key and window."""
    row = insert(QuestionCountRow).values(key=key, window_start=window_start, count=1)
    return session.execute(
        row.on_conflict_do_update(
            index_elements=["key", "window_start"],
            set_={"count": QuestionCountRow.count + 1},
        ).returning(QuestionCountRow.count)
    ).scalar_one()


def delete_counts_before(session: Session, time: datetime) -> None:
    session.execute(
        delete(QuestionCountRow).where(QuestionCountRow.window_start < time)
    )
