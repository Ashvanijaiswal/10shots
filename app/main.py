from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.models import (
    AskQuestionRequest,
    AskQuestionResponse,
    GiveUpRequest,
    GiveUpResponse,
    StartGameRequest,
    StartGameResponse,
)
from app.referee import ask_referee
from app.sessions import create_session, get_session
from app.words import pick_secret_word

app = FastAPI(title="10Shots API")

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
def serve_home():
    index_file = STATIC_DIR / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    return {"message": "10Shots API is running. Add static/index.html to see the UI."}


from app.referee import ask_referee, generate_secret_word
from app.words import pick_secret_word


@app.post("/api/start", response_model=StartGameResponse)
def start_game(payload: StartGameRequest):
    try:
        secret = generate_secret_word(payload.category)
    except Exception:
        secret = pick_secret_word(payload.category)

    session = create_session(
        secret_word=secret,
        category=payload.category,
        max_questions=payload.max_questions,
    )
    return StartGameResponse(
        session_id=session.session_id,
        category=session.category,
        max_questions=session.max_questions,
    )


@app.post("/api/ask", response_model=AskQuestionResponse)
def ask_question(payload: AskQuestionRequest):
    session = get_session(payload.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Game session not found.")
    if session.game_over:
        raise HTTPException(status_code=400, detail="This game is already over.")

    question = payload.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    try:
        result = ask_referee(session.secret_word, question)
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"AI referee unavailable: {str(e)}")

    # Don't penalize the player for invalid open-ended questions
    if result.answer != "Invalid":
        session.questions_used += 1
        session.history.append({"question": question, "answer": result.answer})

    if result.is_correct_guess:
        session.won = True
        session.game_over = True
    elif session.questions_used >= session.max_questions:
        session.game_over = True

    questions_left = max(0, session.max_questions - session.questions_used)

    return AskQuestionResponse(
        answer=result.answer,
        is_correct_guess=result.is_correct_guess,
        questions_used=session.questions_used,
        questions_left=questions_left,
        game_over=session.game_over,
        won=session.won,
        secret_word=session.secret_word if session.game_over else None,
    )


@app.post("/api/give-up", response_model=GiveUpResponse)
def give_up(payload: GiveUpRequest):
    session = get_session(payload.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Game session not found.")

    session.game_over = True
    return GiveUpResponse(
        secret_word=session.secret_word,
        questions_used=session.questions_used,
    )