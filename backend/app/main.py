from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .catalog import FOOD_CATALOG
from .rules import (
    build_substitutions,
    compose_insights,
    detect_foods_from_filename,
    detect_foods_from_text,
    detection_summary,
    get_food,
    scale_nutrition,
)
from .store import (
    authenticate_user,
    barcode_lookup,
    chatbot_reply,
    create_meal_record,
    dashboard_payload,
    extension_note,
    get_profile,
    init_db,
    list_diet_plans,
    list_meals,
    list_users,
    recommendation_payload,
    register_user,
    report_payload,
)
from .vision import classify_image

BASE_DIR = Path(__file__).resolve().parents[2]
FRONTEND_DIR = BASE_DIR / "frontend"

app = FastAPI(
    title="NutriVision Tracker",
    description="AI-powered nutrition monitoring system for normal users with future-ready extension support.",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/assets", StaticFiles(directory=FRONTEND_DIR), name="assets")


class MealSelection(BaseModel):
    food_id: str
    portion_multiplier: float = Field(default=1.0, ge=0.5, le=3.0)


class AnalyzeRequest(BaseModel):
    user_id: str
    filename: str | None = None
    image_base64: str | None = None
    meal_type: str = "lunch"
    selections: list[MealSelection] = Field(default_factory=list)


class LoginRequest(BaseModel):
    email: str
    password: str


class RegisterRequest(BaseModel):
    name: str
    email: str
    password: str
    age: int = 25
    weight: float = 65
    height: float = 170
    diet_type: str = "Mixed"
    activity_level: str = "light"
    goal_type: str = "maintenance"
    medical_conditions: list[str] = Field(default_factory=list)
    daily_calorie_target: int = 2000


class ChatRequest(BaseModel):
    user_id: str
    message: str


class ManualFoodRequest(BaseModel):
    user_id: str
    description: str
    meal_type: str = "lunch"


class VoiceFoodRequest(BaseModel):
    user_id: str
    transcript: str
    meal_type: str = "snack"


def merged_nutrition(foods: list[dict[str, Any]], selections: list[MealSelection]) -> dict[str, float]:
    totals = {key: 0.0 for key in FOOD_CATALOG[0]["nutrition"].keys()}
    multipliers = {selection.food_id: selection.portion_multiplier for selection in selections}
    for food in foods:
        nutrition = scale_nutrition(food["nutrition"], multipliers.get(food["id"], 1.0))
        for key, value in nutrition.items():
            totals[key] += value
    return {key: round(value, 1) for key, value in totals.items()}


def alerts_from_totals(totals: dict[str, float]) -> list[str]:
    alerts = []
    if totals["protein"] < 15:
        alerts.append("Protein is low for a main meal. Consider paneer, curd, dal, eggs, or fish.")
    if totals["sugar"] > 15:
        alerts.append("Sugar is high for a single meal. Try pairing it with protein or fiber.")
    if totals["calories"] > 650:
        alerts.append("This meal is calorie-dense. A lighter dinner or snack may help balance the day.")
    return alerts


def estimate_nutrition_from_candidates(candidates: list[dict[str, Any]], detections: list[dict[str, Any]]) -> dict[str, float]:
    if not candidates:
        return {}
    weights = {item["label"]: max(item.get("confidence", 0.0), 0.01) for item in detections}
    total_weight = sum(weights.get(food["name"], 0.01) for food in candidates)
    estimated = {key: 0.0 for key in candidates[0]["nutrition"].keys()}
    for food in candidates:
        weight = weights.get(food["name"], 0.01) / total_weight
        for key, value in food["nutrition"].items():
            estimated[key] += value * weight
    return {key: round(value, 1) for key, value in estimated.items()}


def build_meal_response(
    *,
    user_id: str,
    foods: list[dict[str, Any]],
    meal_type: str,
    source: str,
    filename: str | None = None,
    vision_result: dict[str, Any] | None = None,
    selections: list[MealSelection] | None = None,
    message: str | None = None,
    save_record: bool = False,
) -> dict[str, Any]:
    totals = merged_nutrition(foods, selections or [])
    detections = vision_result["labels"] if vision_result else detection_summary(foods)
    swaps = build_substitutions(foods, None)
    meal_alerts = alerts_from_totals(totals)
    recommendations = recommendation_payload(user_id)["suggestions"][:2]
    score = min(100, max(62, int(100 - max(0, totals["sugar"] - 10) * 1.5 - max(0, totals["calories"] - 500) * 0.05 + totals["protein"])))

    record = None
    if save_record:
        created_at = datetime.now().replace(microsecond=0).isoformat()
        record = create_meal_record(
            {
                "user_id": user_id,
                "source": source,
                "meal_type": meal_type,
                "file_name": filename or "",
                "detected_foods": [food["name"] for food in foods],
                "nutrition": totals,
                "score": score,
                "alerts": meal_alerts,
                "recommendations": recommendations + swaps,
                "created_at": created_at,
            }
        )

    return {
        "detected_foods": foods,
        "detections": detections,
        "nutrition": totals,
        "alerts": meal_alerts,
        "recommendations": recommendations,
        "substitutions": swaps,
        "insights": compose_insights(foods, None),
        "timeline": [
            {"label": "Input", "detail": message or "Meal input received."},
            {"label": "Recognition", "detail": vision_result["message"] if vision_result else "Matched against the nutrition catalog using text and meal cues."},
            {"label": "Nutrition", "detail": "Calories, macros, and key nutrients calculated."},
            {"label": "Feedback", "detail": "Smart alerts and suggestions prepared for the user."},
        ],
        "score": score,
        "saved_meal": record,
    }


@app.on_event("startup")
def startup() -> None:
    init_db()


@app.get("/api/bootstrap")
def bootstrap() -> dict[str, Any]:
    return {
        "product": {
            "name": "NutriVision Tracker",
            "tagline": "Track food smarter with AI-assisted nutrition analysis and clean daily dashboards.",
        },
        "users": list_users(),
        "foods": FOOD_CATALOG,
        "diet_plans": list_diet_plans(),
        "recent_meals": list_meals(limit=8),
        "extension": extension_note(),
    }


@app.post("/api/auth/login")
def login(payload: LoginRequest) -> dict[str, Any]:
    user = authenticate_user(payload.email, payload.password)
    if not user:
        return {"success": False, "message": "Invalid email or password"}
    return {"success": True, "token": f"demo-token-{user['id']}", "user": user}


@app.post("/api/auth/register")
def register(payload: RegisterRequest) -> dict[str, Any]:
    user = register_user(payload.model_dump())
    return {"success": True, "token": f"demo-token-{user['id']}", "user": user}


@app.get("/api/users/{user_id}/profile")
def profile(user_id: str) -> dict[str, Any]:
    data = get_profile(user_id)
    return data or {"user": None, "profile": None}


@app.get("/api/users/{user_id}/dashboard")
def dashboard(user_id: str) -> dict[str, Any]:
    return dashboard_payload(user_id)


@app.get("/api/users/{user_id}/reports")
def reports(user_id: str) -> dict[str, Any]:
    return report_payload(user_id)


@app.get("/api/users/{user_id}/recommendations")
def recommendations(user_id: str) -> dict[str, Any]:
    return recommendation_payload(user_id)


@app.get("/api/users/{user_id}/history")
def history(user_id: str) -> dict[str, Any]:
    return {"meals": report_payload(user_id)["recent_meals"]}


@app.get("/api/barcode/{code}")
def barcode(code: str) -> dict[str, Any]:
    item = barcode_lookup(code)
    if not item:
        return {"found": False, "item": None}
    barcode_food = {
        "id": f"barcode_{code}",
        "name": item["name"],
        "category": "snack",
        "cuisine": "Packaged",
        "tags": ["barcode", "packaged"],
        "nutrition": item["nutrition"],
        "recommended_for": ["general"],
        "restricted_for": [],
    }
    response = build_meal_response(
        user_id="user-01",
        foods=[barcode_food],
        meal_type=barcode_food["category"],
        source="barcode",
        message=f"Matched barcode {code} to {item['name']}.",
        save_record=False,
    )
    response["found"] = True
    response["item"] = item
    return response


@app.post("/api/chatbot")
def chatbot(payload: ChatRequest) -> dict[str, Any]:
    return chatbot_reply(payload.message, payload.user_id)


@app.post("/api/food/manual-entry")
def manual_entry(payload: ManualFoodRequest) -> dict[str, Any]:
    foods = detect_foods_from_text(payload.description, payload.meal_type) or [next(food for food in FOOD_CATALOG if food["category"] == payload.meal_type)]
    return build_meal_response(
        user_id=payload.user_id,
        foods=foods,
        meal_type=payload.meal_type,
        source="manual",
        message=f"Parsed manual entry: {payload.description}",
        save_record=True,
    )


@app.post("/api/food/voice-entry")
def voice_entry(payload: VoiceFoodRequest) -> dict[str, Any]:
    foods = detect_foods_from_text(payload.transcript, payload.meal_type) or [next(food for food in FOOD_CATALOG if food["category"] == payload.meal_type)]
    return build_meal_response(
        user_id=payload.user_id,
        foods=foods,
        meal_type=payload.meal_type,
        source="voice",
        message=f"Parsed voice entry: {payload.transcript}",
        save_record=True,
    )


@app.post("/api/analyze")
def analyze_meal(payload: AnalyzeRequest) -> dict[str, Any]:
    vision_result = None
    foods = [get_food(selection.food_id) for selection in payload.selections]
    foods = [food for food in foods if food]
    if not foods and payload.image_base64:
        vision_result = classify_image(payload.image_base64)
        if vision_result["kind"] == "food":
            foods = vision_result["matched_foods"]
        elif vision_result["kind"] == "uncertain_food":
            estimated = estimate_nutrition_from_candidates(vision_result["matched_foods"], vision_result["labels"])
            return {
                "detected_foods": [],
                "detections": vision_result["labels"] + vision_result.get("category_labels", []),
                "nutrition": estimated,
                "alerts": [
                    vision_result["message"],
                    "This nutrition is an estimate based on visually similar dishes, not a confirmed exact match.",
                ],
                "recommendations": [
                    "Use manual or voice entry to confirm the exact dish name for better accuracy.",
                    "If this is a mixed rice meal, choose the closest food chip after reviewing the image suggestions.",
                ],
                "substitutions": [],
                "insights": [
                    "The model recognized this as a food image but could not confidently identify the exact dish.",
                    "Top visually similar dishes are shown so you can confirm or correct the result.",
                ],
                "timeline": [
                    {"label": "Input", "detail": "Meal image received"},
                    {"label": "Recognition", "detail": vision_result["message"]},
                    {"label": "Estimation", "detail": "Approximate nutrition calculated from the closest visual matches."},
                    {"label": "Review", "detail": "User confirmation is recommended for exact dish-level accuracy."},
                ],
                "score": 52,
                "saved_meal": None,
            }
        elif vision_result["kind"] == "non_food":
            return {
                "detected_foods": [],
                "detections": vision_result["labels"] + vision_result.get("category_labels", []),
                "nutrition": {},
                "alerts": [vision_result["message"]],
                "recommendations": ["Upload a real meal photo or use manual, voice, or barcode entry."],
                "substitutions": [],
                "insights": ["The uploaded image does not appear to contain food."],
                "timeline": [
                    {"label": "Input", "detail": "Image received"},
                    {"label": "Validation", "detail": vision_result["message"]},
                ],
                "score": 0,
                "saved_meal": None,
            }
    if not foods:
        foods = detect_foods_from_filename(payload.filename)
    if not foods and not payload.image_base64:
        foods = [next(food for food in FOOD_CATALOG if food["category"] == payload.meal_type)]
    if not foods:
        return {
            "detected_foods": [],
            "detections": (vision_result["labels"] + vision_result.get("category_labels", [])) if vision_result else [],
            "nutrition": {},
            "alerts": [vision_result["message"] if vision_result else "No food detected."],
            "recommendations": ["Pick a food chip, use manual entry, or upload a clearer food image."],
            "substitutions": [],
            "insights": ["Image analysis ran, but the meal could not be matched to the current food catalog."],
            "timeline": [
                {"label": "Input", "detail": "Meal image received"},
                {"label": "Recognition", "detail": vision_result["message"] if vision_result else "No recognizable food signal found."},
            ],
            "score": 0,
            "saved_meal": None,
        }

    return build_meal_response(
        user_id=payload.user_id,
        foods=foods,
        meal_type=payload.meal_type,
        source="image" if payload.image_base64 else "assisted",
        filename=payload.filename,
        vision_result=vision_result,
        selections=payload.selections,
        message="Food image or assisted selection received.",
        save_record=True,
    )


@app.get("/api/extension")
def extension() -> dict[str, Any]:
    return extension_note()


@app.get("/")
def root() -> RedirectResponse:
    return RedirectResponse(url="/login")


@app.get("/dashboard")
def dashboard_page() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "pages" / "dashboard.html")


@app.get("/analyze")
def analyze_page() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "pages" / "analyze.html")


@app.get("/plans")
def plans_page() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "pages" / "plans.html")


@app.get("/reports")
def reports_page() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "pages" / "reports.html")


@app.get("/profile")
def profile_page() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "pages" / "profile.html")


@app.get("/login")
def login_page() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "pages" / "login.html")
