from typing import Literal, Optional
from pydantic import BaseModel, Field

Category = Literal["all", "living", "objects", "fictional"]


class RefereeResponse(BaseModel):
    answer: Literal["Yes", "No", "Maybe", "Invalid"] = Field(
        description=(
            "Strict answer to the user's yes/no question about the secret word. "
            "Use 'Invalid' only if the question is truly open-ended."
        )
    )
    is_correct_guess: bool = Field(
        description="True ONLY if the user explicitly guesses the secret word accurately."
    )


MaxQuestions = Literal[10, 12, 15, 20]


class StartGameRequest(BaseModel):
    category: Category = "all"
    max_questions: MaxQuestions = 10


class StartGameResponse(BaseModel):
    session_id: str
    category: Category
    max_questions: int


class AskQuestionRequest(BaseModel):
    session_id: str
    question: str = Field(..., min_length=1, max_length=250)


class AskQuestionResponse(BaseModel):
    answer: Literal["Yes", "No", "Maybe", "Invalid"]
    is_correct_guess: bool
    questions_used: int
    questions_left: int
    game_over: bool
    won: bool
    secret_word: Optional[str] = None  # Only sent when game_over is True


class GiveUpRequest(BaseModel):
    session_id: str


class GiveUpResponse(BaseModel):
    secret_word: str
    questions_used: int