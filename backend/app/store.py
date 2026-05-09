from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any

from .catalog import FOOD_CATALOG

DATA_DIR = Path(__file__).resolve().parent / "data"
STORE_PATH = DATA_DIR / "store.json"

USERS = [
    {
        "id": "user-01",
        "name": "Aarav Sharma",
        "email": "user@nutrivision.app",
        "password": "user123",
        "goal": "Lose weight safely while tracking Indian homemade meals",
    },
    {
        "id": "user-02",
        "name": "Nila Raj",
        "email": "nila@nutrivision.app",
        "password": "nila123",
        "goal": "Maintain a balanced routine with better hydration and protein intake",
    },
]

PROFILES = {
    "user-01": {
        "age": 24,
        "sex": "Male",
        "weight": 74,
        "starting_weight": 78,
        "target_weight": 68,
        "height": 174,
        "diet_type": "Mixed",
        "activity_level": "moderate",
        "goal_type": "weight_loss",
        "medical_conditions": ["mild insulin resistance"],
        "daily_calorie_target": 2100,
        "water_glasses": 7,
        "hydration_target": 10,
        "steps": 8420,
        "weight_history": [78, 77.4, 76.8, 75.9, 75.1, 74.6, 74.0],
        "steps_history": [5100, 6200, 7500, 8000, 9200, 8700, 8420],
        "water_history": [5, 6, 7, 8, 8, 7, 7],
    },
    "user-02": {
        "age": 28,
        "sex": "Female",
        "weight": 59,
        "starting_weight": 59.2,
        "target_weight": 58,
        "height": 163,
        "diet_type": "Vegetarian",
        "activity_level": "light",
        "goal_type": "maintenance",
        "medical_conditions": [],
        "daily_calorie_target": 1850,
        "water_glasses": 5,
        "hydration_target": 8,
        "steps": 6120,
        "weight_history": [59.2, 59.0, 59.1, 58.8, 59.0, 58.9, 59.0],
        "steps_history": [4300, 4700, 5100, 5500, 6100, 6400, 6120],
        "water_history": [4, 5, 6, 5, 6, 5, 5],
    },
}

DIET_PLANS = [
    {
        "id": "plan-weight-loss",
        "name": "Balanced Weight Loss Plan",
        "goal_type": "weight_loss",
        "summary": "Moderate calorie deficit with higher protein and steady fiber intake.",
        "focus": ["portion control", "protein", "fiber", "hydration"],
        "avoid": ["deep fried snacks", "late sugary desserts", "sweetened drinks"],
    },
    {
        "id": "plan-maintenance",
        "name": "Daily Balance Plan",
        "goal_type": "maintenance",
        "summary": "Stable energy, balanced Indian meals, and consistent meal timing.",
        "focus": ["balanced carbs", "healthy fats", "meal timing"],
        "avoid": ["heavy skipping of meals", "very high sodium foods"],
    },
    {
        "id": "plan-muscle-gain",
        "name": "Lean Muscle Gain Plan",
        "goal_type": "muscle_gain",
        "summary": "Higher protein meals with smart snacks and adequate total calories.",
        "focus": ["protein", "post-workout meals", "calorie adequacy"],
        "avoid": ["low-protein breakfasts", "irregular intake"],
    },
]

BARCODES = {
    "8901234567890": {
        "name": "High Protein Yogurt Cup",
        "nutrition": {"calories": 145, "protein": 12, "carbs": 14, "fat": 4, "fiber": 1, "sugar": 8, "sodium": 88, "potassium": 180},
    },
    "8909988776655": {
        "name": "Low Sodium Soup Pack",
        "nutrition": {"calories": 110, "protein": 5, "carbs": 16, "fat": 2, "fiber": 3, "sugar": 4, "sodium": 120, "potassium": 210},
    },
}

SEED_MEALS = [
    {
        "id": 1,
        "user_id": "user-01",
        "source": "image",
        "meal_type": "breakfast",
        "file_name": "idli-breakfast.jpg",
        "detected_foods": ["Idli with Sambar"],
        "nutrition": {"calories": 220, "protein": 9, "carbs": 34, "fat": 5, "fiber": 6, "sugar": 4, "sodium": 410, "potassium": 240},
        "score": 84,
        "alerts": [],
        "recommendations": ["Add curd or sprouts if you want a higher-protein breakfast."],
        "created_at": "2026-04-27T08:15:00",
    },
    {
        "id": 2,
        "user_id": "user-01",
        "source": "manual",
        "meal_type": "lunch",
        "file_name": "roti-dal-home.jpg",
        "detected_foods": ["Roti with Dal"],
        "nutrition": {"calories": 320, "protein": 14, "carbs": 46, "fat": 8, "fiber": 8, "sugar": 4, "sodium": 330, "potassium": 390},
        "score": 91,
        "alerts": [],
        "recommendations": ["Strong lunch choice. Add salad for extra hydration and fiber."],
        "created_at": "2026-04-27T13:05:00",
    },
    {
        "id": 3,
        "user_id": "user-01",
        "source": "voice",
        "meal_type": "snack",
        "file_name": "fruit-bowl.jpeg",
        "detected_foods": ["Fresh Fruit Bowl"],
        "nutrition": {"calories": 150, "protein": 2, "carbs": 34, "fat": 1, "fiber": 5, "sugar": 22, "sodium": 15, "potassium": 330},
        "score": 72,
        "alerts": ["This snack is naturally high in sugar."],
        "recommendations": ["Pair fruit with nuts or yogurt to improve satiety."],
        "created_at": "2026-04-27T17:00:00",
    },
]


def default_store() -> dict[str, Any]:
    return {
        "schema_version": 2,
        "users": deepcopy(USERS),
        "profiles": deepcopy(PROFILES),
        "diet_plans": deepcopy(DIET_PLANS),
        "barcodes": deepcopy(BARCODES),
        "meals": deepcopy(SEED_MEALS),
        "next_meal_id": 4,
    }


def write_store(data: dict[str, Any]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with STORE_PATH.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2)


def init_db() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    defaults = default_store()
    if not STORE_PATH.exists():
        write_store(defaults)
        return

    with STORE_PATH.open("r", encoding="utf-8") as handle:
        current = json.load(handle)

    if current.get("schema_version") != defaults["schema_version"]:
        write_store(defaults)
        return

    updated = False
    for key, value in defaults.items():
        if key not in current:
            current[key] = value
            updated = True

    for user in current.get("users", []):
        base = next((item for item in USERS if item["id"] == user["id"]), None)
        if base:
            for key, value in base.items():
                if key not in user:
                    user[key] = value
                    updated = True

    for user_id, profile in defaults["profiles"].items():
        if user_id not in current["profiles"]:
            current["profiles"][user_id] = profile
            updated = True
        else:
            for key, value in profile.items():
                if key not in current["profiles"][user_id]:
                    current["profiles"][user_id][key] = value
                    updated = True

    if updated:
        write_store(current)


def read_store() -> dict[str, Any]:
    init_db()
    with STORE_PATH.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def scrub_user(user: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in user.items() if key != "password"}


def list_users() -> list[dict[str, Any]]:
    return [scrub_user(user) for user in read_store()["users"]]


def authenticate_user(email: str, password: str) -> dict[str, Any] | None:
    users = read_store()["users"]
    user = next((item for item in users if item["email"].lower() == email.lower() and item["password"] == password), None)
    return scrub_user(user) if user else None


def register_user(payload: dict[str, Any]) -> dict[str, Any]:
    data = read_store()
    new_index = len(data["users"]) + 1
    user_id = f"user-{new_index:02d}"
    user = {
        "id": user_id,
        "name": payload["name"],
        "email": payload["email"],
        "password": payload["password"],
        "goal": payload.get("goal", "Track food and build healthy habits"),
    }
    profile = {
        "age": payload.get("age", 25),
        "sex": payload.get("sex", "Unknown"),
        "weight": payload.get("weight", 65),
        "starting_weight": payload.get("weight", 65),
        "target_weight": payload.get("target_weight", payload.get("weight", 65)),
        "height": payload.get("height", 170),
        "diet_type": payload.get("diet_type", "Mixed"),
        "activity_level": payload.get("activity_level", "light"),
        "goal_type": payload.get("goal_type", "maintenance"),
        "medical_conditions": payload.get("medical_conditions", []),
        "daily_calorie_target": payload.get("daily_calorie_target", 2000),
        "water_glasses": payload.get("water_glasses", 0),
        "hydration_target": payload.get("hydration_target", 8),
        "steps": payload.get("steps", 0),
        "weight_history": [payload.get("weight", 65)],
        "steps_history": [payload.get("steps", 0)],
        "water_history": [payload.get("water_glasses", 0)],
    }
    data["users"].append(user)
    data["profiles"][user_id] = profile
    write_store(data)
    return scrub_user(user)


def get_profile(user_id: str) -> dict[str, Any] | None:
    data = read_store()
    user = next((item for item in data["users"] if item["id"] == user_id), None)
    profile = data["profiles"].get(user_id)
    if not user or not profile:
        return None
    return {"user": scrub_user(user), "profile": profile}


def list_diet_plans() -> list[dict[str, Any]]:
    return read_store()["diet_plans"]


def list_meals(limit: int = 20) -> list[dict[str, Any]]:
    meals = sorted(read_store()["meals"], key=lambda item: (item["created_at"], item["id"]), reverse=True)
    return meals[:limit]


def meals_for_user(user_id: str, limit: int = 20) -> list[dict[str, Any]]:
    meals = [meal for meal in list_meals(limit=100) if meal["user_id"] == user_id]
    return meals[:limit]


def create_meal_record(payload: dict[str, Any]) -> dict[str, Any]:
    data = read_store()
    meal = {"id": data["next_meal_id"], **payload}
    data["next_meal_id"] += 1
    data["meals"].insert(0, meal)
    write_store(data)
    return meal


def barcode_lookup(code: str) -> dict[str, Any] | None:
    return read_store()["barcodes"].get(code)


def extension_note() -> dict[str, Any]:
    return {
        "title": "Future Extension: Patient & Disease-Based System",
        "items": [
            "Doctor dashboard for monitoring prescribed calorie and nutrient targets.",
            "Disease-specific plans for diabetes, hypertension, kidney disease, and obesity.",
            "Hospital meal tracking for served vs consumed food.",
            "Recovery analytics for weight, compliance, and healing support.",
        ],
    }


def recommendation_payload(user_id: str) -> dict[str, Any]:
    profile_data = get_profile(user_id)
    profile = profile_data["profile"] if profile_data else PROFILES["user-01"]
    goal = profile["goal_type"]
    suggestions = [
        "Start breakfast with protein and fiber to reduce random snacking later.",
        "Choose homemade lunches with dal, roti, curd, and one vegetable side.",
        "Keep dinner lighter than lunch and avoid late sugary foods.",
    ]
    if goal == "weight_loss":
        suggestions[0] = "Stay under your daily calorie target and prioritize higher-protein meals."
    elif goal == "maintenance":
        suggestions[1] = "Focus on balanced portions and consistent meal timing more than aggressive restriction."
    else:
        suggestions[2] = "Add one extra protein snack and don't skip post-workout meals."

    swaps = [
        {"title": "Snack swap", "detail": "Replace fried snacks with fruit plus nuts or yogurt."},
        {"title": "Hydration tip", "detail": "Drink water before lunch and dinner to avoid under-hydration."},
        {"title": "Indian meal idea", "detail": "Try roti, dal, sabzi, and curd for a balanced lunch plate."},
    ]

    return {"goal_type": goal, "suggestions": suggestions, "swaps": swaps}


def chatbot_reply(message: str, user_id: str) -> dict[str, Any]:
    profile_data = get_profile(user_id)
    goal = profile_data["profile"]["goal_type"] if profile_data else "maintenance"
    text = message.lower()
    if "what should i eat" in text:
        answer = "A good plan today is a protein-rich breakfast, balanced roti or rice lunch, and a lighter soup or dal dinner."
    elif "healthy" in text:
        answer = "A food is healthier for you when it fits your calorie goal, gives enough protein, and avoids excess sugar or fried fat."
    elif "protein" in text:
        answer = "Easy protein upgrades include dal, paneer, curd, eggs, soy chunks, grilled fish, and sprouts."
    else:
        answer = "Focus on balanced meals, hydration, and steady meal timing for better results."
    if goal == "weight_loss":
        answer += " Keep portions controlled and build each main meal around protein first."
    return {"message": message, "reply": answer}


def nutrition_totals(meals: list[dict[str, Any]]) -> dict[str, float]:
    totals = {"calories": 0.0, "protein": 0.0, "carbs": 0.0, "fat": 0.0, "fiber": 0.0, "sugar": 0.0}
    for meal in meals:
        for key in totals:
            totals[key] += meal["nutrition"].get(key, 0)
    return {key: round(value, 1) for key, value in totals.items()}


def body_metrics(profile: dict[str, Any]) -> dict[str, float]:
    height_m = profile["height"] / 100
    bmi = profile["weight"] / (height_m * height_m) if height_m else 0
    if profile["sex"].lower() == "male":
        bmr = 10 * profile["weight"] + 6.25 * profile["height"] - 5 * profile["age"] + 5
    else:
        bmr = 10 * profile["weight"] + 6.25 * profile["height"] - 5 * profile["age"] - 161
    activity_map = {
        "light": 1.35,
        "moderate": 1.55,
        "active": 1.75,
    }
    tdee = bmr * activity_map.get(profile["activity_level"], 1.35)
    return {"bmi": round(bmi, 1), "bmr": round(bmr), "tdee": round(tdee)}


def goal_gap(profile: dict[str, Any]) -> dict[str, float]:
    current = profile["weight"]
    target = profile.get("target_weight", current)
    return {
        "target_weight": target,
        "remaining_weight": round(abs(current - target), 1),
        "direction": "lose" if current > target else "gain" if current < target else "maintain",
    }


def meal_breakdown(meals: list[dict[str, Any]]) -> list[dict[str, Any]]:
    summary: dict[str, dict[str, Any]] = {}
    for meal in reversed(meals):
        entry = summary.setdefault(
            meal["meal_type"],
            {"meal_type": meal["meal_type"], "calories": 0.0, "foods": [], "count": 0},
        )
        entry["calories"] += meal["nutrition"].get("calories", 0)
        entry["foods"].extend(meal["detected_foods"])
        entry["count"] += 1
    order = ["breakfast", "lunch", "snack", "dinner"]
    result = []
    for meal_type in order:
        if meal_type in summary:
            item = summary[meal_type]
            result.append(
                {
                    "meal_type": meal_type,
                    "calories": round(item["calories"], 1),
                    "foods": ", ".join(item["foods"][:3]),
                    "count": item["count"],
                }
            )
    return result


def daily_streak(meals: list[dict[str, Any]]) -> int:
    if not meals:
        return 0
    dates = sorted({meal["created_at"].split("T")[0] for meal in meals}, reverse=True)
    streak = 1
    for current, previous in zip(dates, dates[1:]):
        if current == previous:
            continue
        streak += 1
    return streak


def weekly_patterns(meals: list[dict[str, Any]], calorie_target: int) -> dict[str, Any]:
    if not meals:
        return {"average_calories": 0, "on_target_days": 0, "best_day": None, "worst_day": None}

    grouped: dict[str, dict[str, Any]] = {}
    for meal in meals:
        date = meal["created_at"].split("T")[0]
        item = grouped.setdefault(date, {"date": date, "calories": 0.0, "protein": 0.0, "carbs": 0.0, "fat": 0.0})
        item["calories"] += meal["nutrition"].get("calories", 0)
        item["protein"] += meal["nutrition"].get("protein", 0)
        item["carbs"] += meal["nutrition"].get("carbs", 0)
        item["fat"] += meal["nutrition"].get("fat", 0)

    days = list(grouped.values())
    for day in days:
        day["difference"] = abs(day["calories"] - calorie_target)
    best_day = min(days, key=lambda item: item["difference"])
    worst_day = max(days, key=lambda item: item["difference"])
    on_target_days = sum(1 for day in days if day["difference"] <= calorie_target * 0.1)
    average_calories = round(sum(day["calories"] for day in days) / len(days))
    return {
        "average_calories": average_calories,
        "on_target_days": on_target_days,
        "best_day": best_day,
        "worst_day": worst_day,
        "days": days,
    }


def alert_messages(profile: dict[str, Any], totals: dict[str, float]) -> list[str]:
    alerts = []
    if totals["protein"] < 50:
        alerts.append("Low protein intake detected. Add paneer, curd, dal, eggs, or grilled protein today.")
    if totals["sugar"] > 35:
        alerts.append("Sugar intake is trending high. Prefer whole fruit over packaged sweets or drinks.")
    if totals["carbs"] > 230:
        alerts.append("Carbohydrate intake is above your balanced range for the day.")
    if profile["water_glasses"] < 6:
        alerts.append("Hydration reminder: drink at least 2 more glasses of water today.")
    return alerts or ["No major alerts right now. Keep your meals balanced and stay hydrated."]


def dashboard_payload(user_id: str) -> dict[str, Any]:
    profile_data = get_profile(user_id)
    profile = profile_data["profile"] if profile_data else PROFILES["user-01"]
    user = profile_data["user"] if profile_data else scrub_user(USERS[0])
    meals = meals_for_user(user_id, limit=10)
    totals = nutrition_totals(meals)
    calorie_target = profile["daily_calorie_target"]
    nutrition_score = min(100, max(64, int(100 - abs(calorie_target - totals["calories"]) / max(calorie_target, 1) * 100)))
    metrics = body_metrics(profile)
    gap = goal_gap(profile)
    breakdown = meal_breakdown(meals)
    remaining = max(calorie_target - totals["calories"], 0)

    return {
        "welcome_name": user["name"],
        "goal": user["goal"],
        "summary_cards": [
            {"label": "Calories", "value": totals["calories"], "suffix": "kcal"},
            {"label": "Remaining", "value": remaining, "suffix": "kcal"},
            {"label": "Nutrition Score", "value": nutrition_score, "suffix": "/100"},
            {"label": "Water Intake", "value": profile["water_glasses"], "suffix": "glasses"},
        ],
        "macro_cards": [
            {"label": "Carbohydrates", "value": totals["carbs"], "target": 240},
            {"label": "Protein", "value": totals["protein"], "target": 110},
            {"label": "Fats", "value": totals["fat"], "target": 75},
        ],
        "meal_cards": meals[:3],
        "alerts": alert_messages(profile, totals),
        "calorie_ring": {
            "consumed": totals["calories"],
            "target": calorie_target,
            "remaining": remaining,
            "percent": min(100, round((totals["calories"] / max(calorie_target, 1)) * 100)),
        },
        "hydration": {
            "consumed": profile["water_glasses"],
            "target": profile.get("hydration_target", 8),
            "history": profile.get("water_history", []),
        },
        "body_metrics": metrics,
        "goal_setup": {
            "goal_type": profile["goal_type"],
            "target_weight": gap["target_weight"],
            "remaining_weight": gap["remaining_weight"],
            "direction": gap["direction"],
            "daily_target": calorie_target,
        },
        "meal_breakdown": breakdown,
        "fitness": {
            "steps": profile["steps"],
            "calories_burned": int(profile["steps"] * 0.04),
            "weight_history": profile["weight_history"],
            "steps_history": profile["steps_history"],
        },
    }


def report_payload(user_id: str) -> dict[str, Any]:
    profile_data = get_profile(user_id)
    profile = profile_data["profile"] if profile_data else PROFILES["user-01"]
    meals = meals_for_user(user_id, limit=20)
    totals = nutrition_totals(meals)
    plan = next((item for item in DIET_PLANS if item["goal_type"] == profile["goal_type"]), DIET_PLANS[1])
    metrics = body_metrics(profile)
    weekly = weekly_patterns(meals, profile["daily_calorie_target"])
    return {
        "recent_meals": meals[:8],
        "totals": totals,
        "weight_history": profile["weight_history"],
        "steps_history": profile["steps_history"],
        "water_history": profile.get("water_history", []),
        "plan": plan,
        "body_metrics": metrics,
        "weekly": weekly,
        "streak": daily_streak(meals),
        "extension": extension_note(),
    }
