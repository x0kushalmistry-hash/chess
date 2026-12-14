"""AI difficulty definitions. These are engine settings, NOT calibrated Elo ratings."""
LEVELS = [
    {"name": "Beginner", "skill": 0, "depth": 1},
    {"name": "Easy", "skill": 4, "depth": 3},
    {"name": "Medium", "skill": 9, "depth": 6},
    {"name": "Hard", "skill": 14, "depth": 10},
    {"name": "Expert", "skill": 20, "depth": 16},
    {"name": "Maximum Strength", "skill": 20, "depth": None},
]
LEVEL_NAMES = [l["name"] for l in LEVELS]
