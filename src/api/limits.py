import hashlib
import hmac
from datetime import UTC, datetime, timedelta

from fastapi import HTTPException, Request, status

from src.core.chat_config import chat_settings
from src.db.question_counts import add_question, delete_counts_before
from src.db.session import SessionLocal


def get_visitor_ip(request: Request) -> str:
    """Read the visitor's IP. Vercel sets this header, so it cannot be faked."""
    client = request.client.host if request.client else "unknown"
    return request.headers.get("x-forwarded-for", client)


def hash_ip(ip: str) -> str:
    """Hide an IP, but give the same result each time, so it can be counted."""
    key = chat_settings.ip_hash_key.get_secret_value()
    return hmac.new(key.encode(), ip.encode(), hashlib.sha256).hexdigest()


def too_many_questions(message: str, retry_after: timedelta) -> HTTPException:
    return HTTPException(
        status.HTTP_429_TOO_MANY_REQUESTS,
        message,
        headers={"Retry-After": str(int(retry_after.total_seconds()) + 1)},
    )


def check_question_limits(request: Request) -> None:
    """Count this question, and stop it if a limit is reached."""
    now = datetime.now(UTC)
    minute = now.replace(second=0, microsecond=0)
    day = minute.replace(hour=0, minute=0)

    tomorrow = day + timedelta(days=1) - now
    visitor = hash_ip(get_visitor_ip(request))

    # Raising an error undoes the count, so refused questions do not use up the day
    with SessionLocal.begin() as session:
        visitor_total = add_question(session, visitor, minute)
        if visitor_total > chat_settings.questions_per_minute:
            raise too_many_questions(
                "Too many questions. Try again in a minute.",
                minute + timedelta(minutes=1) - now,
            )

        # Its own key, because the first minute of the day starts when the day does
        visitor_day_total = add_question(session, f"{visitor}:day", day)
        if visitor_day_total > chat_settings.questions_per_visitor_per_day:
            raise too_many_questions(
                "You have reached your daily question limit. Try again tomorrow.",
                tomorrow,
            )

        day_total = add_question(session, "all", day)
        if day_total > chat_settings.questions_per_day:
            raise too_many_questions(
                "The daily question limit is reached. Try again tomorrow.",
                tomorrow,
            )
        if day_total == 1:
            delete_counts_before(session, day)
