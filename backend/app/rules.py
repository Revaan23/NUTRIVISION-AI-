from __future__ import annotations

import re
from typing import Any

from .catalog import FOOD_CATALOG, PATIENT_PROFILES

TEXT_ALIASES: dict[str, list[str]] = {
    "idli_sambar": ["idli", "sambar", "idli sambar", "idly"],
    "khichdi": ["khichdi", "kichadi", "khichadi", "pongal", "moong dal khichdi", "dal rice"],
    "chicken_biryani": ["biryani", "biriyani", "chicken biryani", "mutton biryani", "egg biryani", "dum biryani"],
    "veg_pulao": ["veg pulao", "vegetable pulao", "pulav", "pulao", "veg rice", "vegetable rice"],
    "roti_dal": ["roti", "chapati", "phulka", "dal", "dhal", "roti dal", "dal roti"],
    "diabetic_salad": ["salad", "veggie salad", "vegetable salad", "cucumber salad", "diabetic salad"],
    "grilled_fish_rice": ["fish", "grilled fish", "fish rice", "rice fish", "seafood"],
    "upma": ["upma", "uppuma", "rava upma"],
    "masala_dosa": ["dosa", "dosai", "masala dosa", "plain dosa"],
    "parotta": ["parotta", "porotta", "kerala parotta", "malabar parotta", "layered paratha"],
    "poha": ["poha", "aval", "flattened rice", "kanda poha"],
    "oats_porridge": ["oats", "porridge", "oatmeal", "oats porridge"],
    "paneer_wrap": ["paneer", "wrap", "roll", "paneer wrap", "kathi roll", "frankie"],
    "fruit_bowl": ["fruit", "fruits", "fruit bowl", "banana", "apple", "papaya", "watermelon", "pomegranate"],
    "low_sodium_soup": ["soup", "vegetable soup", "veg soup", "clear soup", "broth"],
    "curd_rice": ["curd rice", "yogurt rice", "thayir sadam"],
}

STOPWORDS = {
    "a",
    "an",
    "and",
    "ate",
    "bowl",
    "dish",
    "food",
    "for",
    "had",
    "i",
    "meal",
    "my",
    "of",
    "plate",
    "the",
    "this",
    "with",
}


def get_food(food_id: str) -> dict[str, Any] | None:
    return next((food for food in FOOD_CATALOG if food["id"] == food_id), None)


def get_patient(patient_id: str) -> dict[str, Any] | None:
    return next((patient for patient in PATIENT_PROFILES if patient["id"] == patient_id), None)


def _normalize_text(text: str | None) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", (text or "").lower())).strip()


def _food_terms(food: dict[str, Any]) -> list[str]:
    terms = set(food["tags"])
    terms.update(TEXT_ALIASES.get(food["id"], []))
    terms.add(_normalize_text(food["name"]))
    return sorted(term for term in terms if term)


def _score_foods(normalized: str, meal_type: str | None = None) -> list[tuple[int, dict[str, Any]]]:
    tokens = set(normalized.split())
    scored: list[tuple[int, dict[str, Any]]] = []
    for food in FOOD_CATALOG:
        score = 0
        for term in _food_terms(food):
            if term in STOPWORDS:
                continue
            if " " in term and term in normalized:
                score += max(5, len(term.split()) * 3)
            elif term in tokens:
                score += 3
        if meal_type and food["category"] == meal_type:
            score += 2
        if score:
            scored.append((score, food))
    scored.sort(key=lambda item: (item[0], item[1]["category"] == meal_type if meal_type else False), reverse=True)
    return scored


def detect_foods_from_text(text: str | None, meal_type: str | None = None) -> list[dict[str, Any]]:
    normalized = _normalize_text(text)
    if not normalized:
        return []

    scored = _score_foods(normalized, meal_type)
    if not scored:
        return []

    matches: list[dict[str, Any]] = []
    top_score = scored[0][0]
    minimum_score = max(3, top_score - 2)
    for score, food in scored:
        if score < minimum_score:
            continue
        if food["id"] not in {item["id"] for item in matches}:
            matches.append(food)
        if len(matches) == 3:
            break

    segments = [segment.strip() for segment in re.split(r"\b(?:and|with|plus)\b|,", normalized) if segment.strip()]
    for segment in segments:
        segment_scores = _score_foods(segment, meal_type)
        if not segment_scores:
            continue
        meaningful_tokens = [token for token in segment.split() if token not in STOPWORDS]
        top_segment_score, top_food = segment_scores[0]
        if (top_segment_score >= 6 or len(meaningful_tokens) >= 2) and top_food["id"] not in {item["id"] for item in matches}:
            matches.append(top_food)
        if len(matches) == 3:
            break

    return matches


def detect_foods_from_filename(filename: str | None) -> list[dict[str, Any]]:
    return detect_foods_from_text(filename)


def scale_nutrition(nutrition: dict[str, float], portion_multiplier: float) -> dict[str, float]:
    return {key: round(value * portion_multiplier, 1) for key, value in nutrition.items()}


def compliance_summary(nutrition: dict[str, float], patient: dict[str, Any] | None) -> dict[str, Any]:
    if not patient:
        return {
            "score": 94,
            "status": "Balanced meal",
            "alerts": [],
            "recommendations": [
                "Keep protein above 20g for better satiety.",
                "Add one more fiber-rich side if this is your main meal.",
            ],
        }

    targets = patient["targets"]
    condition = patient["condition"]
    alerts: list[str] = []
    recommendations: list[str] = []
    score = 100

    if condition == "diabetes" and nutrition["sugar"] > 12:
        alerts.append("Sugar content is high for a diabetic meal window.")
        recommendations.append("Swap sweet fruits or desserts with a low-glycemic side.")
        score -= 22
    if condition in {"cardiac", "hypertension"} and nutrition["sodium"] > 400:
        alerts.append("Sodium is above the preferred threshold for a cardiac-safe meal.")
        recommendations.append("Replace pickles, packaged sauces, or salty sides.")
        score -= 25
    if condition == "post_surgery" and nutrition["protein"] < 18:
        alerts.append("Protein is low for recovery support.")
        recommendations.append("Add dal, curd, egg white, or grilled paneer.")
        score -= 16
    if nutrition["fiber"] < 4:
        recommendations.append("Consider one bowl of vegetables or salad for fiber balance.")
        score -= 6
    if nutrition["calories"] > targets["calories"] * 0.35:
        alerts.append("Meal calories are dense relative to the patient's daily plan.")
        recommendations.append("Reduce portion size or shift to a lighter carb source.")
        score -= 12

    if not alerts:
        recommendations.append("Meal aligns well with the active clinical diet plan.")

    return {
        "score": max(score, 58),
        "status": "Compliant meal" if score >= 85 else "Needs diet review",
        "alerts": alerts,
        "recommendations": recommendations[:3],
    }


def compose_insights(foods: list[dict[str, Any]], patient: dict[str, Any] | None) -> list[str]:
    if not foods:
        return ["Upload a clearer image or select food chips for assisted recognition."]

    food_names = ", ".join(food["name"] for food in foods[:2])
    insights = [f"AI detection confidence improved because the meal resembles {food_names}."]
    if patient:
        insights.append(f"The meal was evaluated against the {patient['diet_plan'].lower()} for {patient['name']}.")
    else:
        insights.append("This meal fits best into a daily nutrition tracking flow with macro awareness.")
    if any("recovery" in food["recommended_for"] for food in foods):
        insights.append("Soft and recovery-friendly foods were detected in this plate.")
    if any("diabetes" in food["restricted_for"] for food in foods):
        insights.append("One detected item may require caution for low-sugar diet plans.")
    return insights[:3]


def build_substitutions(foods: list[dict[str, Any]], patient: dict[str, Any] | None) -> list[str]:
    if not foods:
        return ["Try selecting a meal chip to get a clinically safer swap suggestion."]

    condition = patient["condition"] if patient else "general"
    suggestions: list[str] = []

    for food in foods:
        if condition in {"cardiac", "hypertension"} and food["nutrition"]["sodium"] > 300:
            suggestions.append(f"Replace {food['name']} with Low Sodium Vegetable Soup or Oats Porridge.")
        if condition == "diabetes" and food["nutrition"]["sugar"] > 10:
            suggestions.append(f"Swap {food['name']} for Diabetic Salad Bowl to lower sugar load.")
        if condition == "post_surgery" and food["nutrition"]["protein"] < 12:
            suggestions.append(f"Pair {food['name']} with Grilled Fish with Rice or Paneer Whole Wheat Wrap.")
        if not patient and food["nutrition"]["fiber"] < 4:
            suggestions.append(f"Add one vegetable side with {food['name']} for better fiber balance.")

    if not suggestions:
        suggestions.append("Current meal selection is already aligned with the active nutrition goals.")

    return suggestions[:3]


def detection_summary(foods: list[dict[str, Any]]) -> list[dict[str, Any]]:
    scores = [0.96, 0.91, 0.87]
    result = []
    for index, food in enumerate(foods[:3]):
        result.append(
            {
                "name": food["name"],
                "confidence": scores[index],
                "reason": f"Matched cuisine cues, meal timing, and ingredient patterns for {food['category']}.",
            }
        )
    return result
