import time
from google import genai
from google.genai import errors, types
from app.config import GEMINI_API_KEY, MODELS
from app.models import RefereeResponse
from app.models import Category
client = genai.Client(api_key=GEMINI_API_KEY)

def generate_secret_word(category: Category = "all") -> str:
    category_guides = {
        "all": "any well-known real person, animal, everyday object, place, brand, or fictional character",
        "living": "a well-known real person (living or historical), animal, or living creature",
        "objects": "a well-known everyday object, food, vehicle, invention, or brand",
        "fictional": "a well-known fictional character from movies, TV, books, comics, anime, or video games",
    }

    prompt = f"""
    Pick ONE random, universally recognizable secret word/name for a 10-Questions guessing game.
    Category: {category_guides.get(category, category_guides['all'])}.

    Rules:
    - Choose something creative and varied—avoid overly generic clichés like Lion, Elephant, Einstein, Kangaroo, or Dolphin.
    - It should be famous enough that most players can reasonably guess it with Yes/No questions.
    - Return ONLY the word or name itself (1 to 3 words max), with no quotes, punctuation, or explanation.
    """

    for model_name in MODELS:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=1.2,  # Higher temperature = more variety
                ),
            )
            word = response.text.strip().strip('"').strip("'")
            if word:
                return word
        except errors.ServerError as e:
            if e.code == 503:
                continue
            raise

    raise RuntimeError("Could not generate a secret word.")


def ask_referee(secret_word: str, user_question: str) -> RefereeResponse:
    prompt = f"""
    You are a truthful, fair referee playing a 10-Questions guessing game called 10Shots.
    The secret word is: "{secret_word}".

    The player asked: "{user_question}"

    Rules:
    - Never reveal the secret word.
    - Be lenient with grammar, spelling, missing question marks, or informal phrasing. As long as the player's intent can be reasonably answered with Yes, No, or Maybe (e.g., "is this available to sell in market" -> means "Can you buy this in a market?"), answer it instead of marking it Invalid.
    - Deceased real people (e.g., Einstein) count as a "person" and as "living/was once alive" if asked generally, NOT as a non-living object like a chair. Answer "No" only if specifically asked if they are "currently alive".
    - Fictional characters count as "fictional", NOT as real living humans or non-living objects.
    - If the player explicitly guesses the secret word (e.g., "Is it {secret_word}?"), set answer="Yes" and is_correct_guess=True.
    - If the question is a valid yes/no question, answer truthfully with "Yes", "No", or "Maybe" (for edge cases or partially true traits).
    - Only set answer="Invalid" if the question is truly open-ended (like "what color is it?" or "give me a hint").
    """

    last_error = None
    for model_name in MODELS:
        for attempt in range(2):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=RefereeResponse,
                    ),
                )
                return RefereeResponse.model_validate_json(response.text)
            except errors.ServerError as e:
                last_error = e
                if e.code == 503:
                    wait = 2**attempt
                    time.sleep(wait)
                    continue
                raise

    raise last_error