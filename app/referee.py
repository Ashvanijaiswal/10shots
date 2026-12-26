import time
from google import genai
from google.genai import errors, types
from app.config import GEMINI_API_KEY, MODELS
from app.models import RefereeResponse
from app.models import Category
import random
from collections import deque
from app.models import Category


client = genai.Client(api_key=GEMINI_API_KEY)

# Remembers the last 30 generated words so players don't get repeats
_recent_words: deque[str] = deque(maxlen=30)

SUB_THEMES: dict[str, list[str]] = {
    "living": [
        "a famous historical leader",
        "a well-known athlete",
        "a famous musician or singer",
        "a famous scientist or inventor",
        "a famous actor or filmmaker",
        "a bird or sea creature",
        "a wild land animal",
        "a pet or farm animal",
        "a reptile, amphibian, or insect",
    ],
    "objects": [
        "a kitchen appliance or utensil",
        "a piece of furniture",
        "a musical instrument",
        "a vehicle or mode of transport",
        "a popular food or dish",
        "a sport or game equipment",
        "a piece of everyday technology",
        "a clothing item or accessory",
        "a famous global brand",
    ],
    "fictional": [
        "a superhero or supervillain",
        "a classic movie or TV character",
        "an animated or cartoon character",
        "a famous book or novel character",
        "a video game character",
        "an anime or manga character",
    ],
}



def generate_secret_word(category: Category = "all") -> str:
    if category == "all":
        all_themes = [t for themes in SUB_THEMES.values() for t in themes]
        chosen_theme = random.choice(all_themes)
    else:
        chosen_theme = random.choice(SUB_THEMES.get(category, SUB_THEMES["objects"]))

    # Random starting letter forces huge variety
    letter = random.choice("ABCDEFGHJKLMNOPRSTW")
    avoid_list = ", ".join(_recent_words) if _recent_words else "Platypus"

    prompt = f"""
    Pick ONE universally recognizable secret word/name for a 10-Questions guessing game.
    Specific theme: {chosen_theme}.
    It should ideally start with the letter "{letter}".
    Do NOT use any of these recent words: {avoid_list}.

    Rules:
    - Make it famous enough that most players can reasonably guess it with Yes/No questions.
    - Return ONLY the word or name itself (1 to 3 words max), with no quotes, punctuation, or explanation.
    """

    for model_name in MODELS:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=1.3,
                ),
            )
            word = response.text.strip().strip('"').strip("'")
            if word and word.lower() not in {w.lower() for w in _recent_words}:
                _recent_words.append(word)
                return word
        except errors.ServerError as e:
            if e.code == 503:
                continue
            raise

    raise RuntimeError("Could not generate a unique secret word.")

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