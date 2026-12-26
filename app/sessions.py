import uuid
from dataclasses import dataclass, field
from app.config import DEFAULT_MAX_QUESTIONS
from app.models import Category


@dataclass
class GameSession:
    session_id: str
    secret_word: str
    category: Category
    max_questions: int = DEFAULT_MAX_QUESTIONS
    questions_used: int = 0
    history: list[dict] = field(default_factory=list)
    game_over: bool = False
    won: bool = False


_sessions: dict[str, GameSession] = {}


def create_session(
    secret_word: str,
    category: Category,
    max_questions: int = DEFAULT_MAX_QUESTIONS,
) -> GameSession:
    session_id = str(uuid.uuid4())
    session = GameSession(
        session_id=session_id,
        secret_word=secret_word,
        category=category,
        max_questions=max_questions,
    )
    _sessions[session_id] = session
    return session


def get_session(session_id: str) -> GameSession | None:
    return _sessions.get(session_id)


def delete_session(session_id: str) -> None:
    _sessions.pop(session_id, None)