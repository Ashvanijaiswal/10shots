import random
from app.models import Category

WORD_BANK: dict[str, list[str]] = {
    "living": [
        "Elephant",
        "Einstein",
        "Dolphin",
        "Lion",
        "Shakespeare",
        "Penguin",
        "Kangaroo",
        "Cleopatra",
    ],
    "objects": [
        "Facebook",
        "Smartphone",
        "Airplane",
        "Pizza",
        "Guitar",
        "Chair",
        "Telescope",
        "Refrigerator",
    ],
    "fictional": [
        "Batman",
        "Harry Potter",
        "Spider-Man",
        "Sherlock Holmes",
        "Iron Man",
        "Pikachu",
        "Darth Vader",
        "Yoda",
    ],
}


def pick_secret_word(category: Category = "all") -> str:
    if category == "all":
        pool = [word for words in WORD_BANK.values() for word in words]
    else:
        pool = WORD_BANK.get(category, WORD_BANK["objects"])
    return random.choice(pool)