from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from .catalog import FOOD_CATALOG, PATIENT_PROFILES

DATA_DIR = Path(__file__).resolve().parent / "data"
DB_PATH = DATA_DIR / "nutrivision.db"

USERS = [
    {"id": "user-01", "name": "Dr. Kavya Shah", "role": "doctor", "department": "Clinical Nutrition", "goal": "Approve prescriptions and review alerts"},
    {"id": "user-02", "name": "Mira Nair", "role": "dietitian", "department": "Hospital Dietetics", "goal": "Monitor compliance and tune meal plans"},
    {"id": "user-03", "name": "Ward Station A", "role": "admin", "department": "Operations", "goal": "Track tray quality and shift-level performance"},
    {"id": "user-04", "name": "Self Tracking User", "role": "patient", "department": "Personal", "goal": "Improve daily food quality and balance"},
]

DIET_PLANS = [
    {
        "id": "plan-diabetes",
        "name": "Diabetic Control Plan",
        "condition": "diabetes",
        "summary": "Moderate carbs, high fiber, low added sugar.",
        "meal_pattern": "3 balanced meals and 2 low-glycemic snacks",
        "focus_nutrients": ["fiber", "protein", "sugar"],
        "avoid": ["sweet desserts", "refined flour", "sweetened drinks"],
        "targets": {"calories": 1600, "protein": 70, "carbs": 180, "fat": 45, "fiber": 30, "sugar": 35, "sodium": 1800},
    },
    {
        "id": "plan-cardiac",
        "name": "Cardiac Low Sodium Plan",
        "condition": "cardiac",
        "summary": "Low sodium, moderate fat, heart-safe meal timing.",
        "meal_pattern": "Low-salt meals with steady hydration and vegetable sides",
        "focus_nutrients": ["sodium", "fat", "fiber"],
        "avoid": ["fried food", "pickles", "packaged sauces"],
        "targets": {"calories": 1800, "protein": 75, "carbs": 210, "fat": 50, "fiber": 32, "sugar": 40, "sodium": 1400},
    },
    {
        "id": "plan-recovery",
        "name": "Post Surgery Recovery Plan",
        "condition": "post_surgery",
        "summary": "Soft, high-protein, easy-to-digest meals for recovery.",
        "meal_pattern": "Protein-focused meals with soft texture and clinical monitoring",
        "focus_nutrients": ["protein", "calories", "fiber"],
        "avoid": ["very spicy foods", "dry foods", "heavy fried meals"],
        "targets": {"calories": 2000, "protein": 95, "carbs": 220, "fat": 55, "fiber": 26, "sugar": 45, "sodium": 1900},
    },
]

SEED_MEALS = [
    {
        "user_id": "user-02",
        "patient_id": "patient-108",
        "mode": "hospital",
        "meal_type": "breakfast",
        "file_name": "idli-breakfast.jpg",
        "detected_foods": ["Idli with Sambar"],
        "nutrition": {"calories": 220, "protein": 9, "carbs": 34, "fat": 5, "fiber": 6, "sugar": 4, "sodium": 410},
        "score": 88,
        "status": "Compliant meal",
        "alerts": ["Monitor sodium across the rest of the day."],
        "recommendations": ["Pair with unsweetened curd for more protein."],
        "created_at": "2026-04-13T08:10:00",
    },
    {
        "user_id": "user-04",
        "patient_id": None,
        "mode": "general",
        "meal_type": "lunch",
        "file_name": "roti-dal-home.jpg",
        "detected_foods": ["Roti with Dal"],
        "nutrition": {"calories": 320, "protein": 14, "carbs": 46, "fat": 8, "fiber": 8, "sugar": 4, "sodium": 330},
        "score": 94,
        "status": "Balanced meal",
        "alerts": [],
        "recommendations": ["Add cucumber salad for extra hydration and fiber."],
        "created_at": "2026-04-13T12:45:00",
    },
    {
        "user_id": "user-01",
        "patient_id": "patient-203",
        "mode": "hospital",
        "meal_type": "snack",
        "file_name": "paneer-wrap-snack.jpg",
        "detected_foods": ["Paneer Whole Wheat Wrap"],
        "nutrition": {"calories": 330, "protein": 18, "carbs": 30, "fat": 14, "fiber": 6, "sugar": 5, "sodium": 430},
        "score": 74,
        "status": "Needs diet review",
        "alerts": ["Sodium is above the preferred threshold for a cardiac-safe meal."],
        "recommendations": ["Replace packaged sauces and use a low-sodium soup pairing."],
        "created_at": "2026-04-13T15:05:00",
    },
]


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    try:
        yield connection
        connection.commit()
    finally:
        connection.close()


def init_db() -> None:
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                role TEXT NOT NULL,
                department TEXT NOT NULL,
                goal TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS patients (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                ward TEXT NOT NULL,
                condition TEXT NOT NULL,
                diet_plan TEXT NOT NULL,
                targets_json TEXT NOT NULL,
                restrictions_json TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS diet_plans (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                condition TEXT NOT NULL,
                summary TEXT NOT NULL,
                meal_pattern TEXT NOT NULL,
                focus_nutrients_json TEXT NOT NULL,
                avoid_json TEXT NOT NULL,
                targets_json TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS meals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT,
                patient_id TEXT,
                mode TEXT NOT NULL,
                meal_type TEXT NOT NULL,
                file_name TEXT,
                detected_foods_json TEXT NOT NULL,
                nutrition_json TEXT NOT NULL,
                score INTEGER NOT NULL,
                status TEXT NOT NULL,
                alerts_json TEXT NOT NULL,
                recommendations_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            """
        )

        if cursor.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
            cursor.executemany(
                "INSERT INTO users (id, name, role, department, goal) VALUES (:id, :name, :role, :department, :goal)",
                USERS,
            )

        if cursor.execute("SELECT COUNT(*) FROM patients").fetchone()[0] == 0:
            cursor.executemany(
                """
                INSERT INTO patients (id, name, ward, condition, diet_plan, targets_json, restrictions_json)
                VALUES (:id, :name, :ward, :condition, :diet_plan, :targets_json, :restrictions_json)
                """,
                [
                    {
                        "id": patient["id"],
                        "name": patient["name"],
                        "ward": patient["ward"],
                        "condition": patient["condition"],
                        "diet_plan": patient["diet_plan"],
                        "targets_json": json.dumps(patient["targets"]),
                        "restrictions_json": json.dumps(patient["restrictions"]),
                    }
                    for patient in PATIENT_PROFILES
                ],
            )

        if cursor.execute("SELECT COUNT(*) FROM diet_plans").fetchone()[0] == 0:
            cursor.executemany(
                """
                INSERT INTO diet_plans (
                    id, name, condition, summary, meal_pattern, focus_nutrients_json, avoid_json, targets_json
                ) VALUES (
                    :id, :name, :condition, :summary, :meal_pattern, :focus_nutrients_json, :avoid_json, :targets_json
                )
                """,
                [
                    {
                        **plan,
                        "focus_nutrients_json": json.dumps(plan["focus_nutrients"]),
                        "avoid_json": json.dumps(plan["avoid"]),
                        "targets_json": json.dumps(plan["targets"]),
                    }
                    for plan in DIET_PLANS
                ],
            )

        if cursor.execute("SELECT COUNT(*) FROM meals").fetchone()[0] == 0:
            cursor.executemany(
                """
                INSERT INTO meals (
                    user_id, patient_id, mode, meal_type, file_name, detected_foods_json, nutrition_json,
                    score, status, alerts_json, recommendations_json, created_at
                ) VALUES (
                    :user_id, :patient_id, :mode, :meal_type, :file_name, :detected_foods_json, :nutrition_json,
                    :score, :status, :alerts_json, :recommendations_json, :created_at
                )
                """,
                [
                    {
                        **meal,
                        "detected_foods_json": json.dumps(meal["detected_foods"]),
                        "nutrition_json": json.dumps(meal["nutrition"]),
                        "alerts_json": json.dumps(meal["alerts"]),
                        "recommendations_json": json.dumps(meal["recommendations"]),
                    }
                    for meal in SEED_MEALS
                ],
            )


def row_to_patient(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "name": row["name"],
        "ward": row["ward"],
        "condition": row["condition"],
        "diet_plan": row["diet_plan"],
        "targets": json.loads(row["targets_json"]),
        "restrictions": json.loads(row["restrictions_json"]),
    }


def row_to_plan(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "name": row["name"],
        "condition": row["condition"],
        "summary": row["summary"],
        "meal_pattern": row["meal_pattern"],
        "focus_nutrients": json.loads(row["focus_nutrients_json"]),
        "avoid": json.loads(row["avoid_json"]),
        "targets": json.loads(row["targets_json"]),
    }


def row_to_meal(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "user_id": row["user_id"],
        "patient_id": row["patient_id"],
        "mode": row["mode"],
        "meal_type": row["meal_type"],
        "file_name": row["file_name"],
        "detected_foods": json.loads(row["detected_foods_json"]),
        "nutrition": json.loads(row["nutrition_json"]),
        "score": row["score"],
        "status": row["status"],
        "alerts": json.loads(row["alerts_json"]),
        "recommendations": json.loads(row["recommendations_json"]),
        "created_at": row["created_at"],
    }


def list_users() -> list[dict[str, Any]]:
    with get_connection() as connection:
        rows = connection.execute("SELECT * FROM users ORDER BY role, name").fetchall()
    return [dict(row) for row in rows]


def list_patients() -> list[dict[str, Any]]:
    with get_connection() as connection:
        rows = connection.execute("SELECT * FROM patients ORDER BY name").fetchall()
    return [row_to_patient(row) for row in rows]


def list_diet_plans() -> list[dict[str, Any]]:
    with get_connection() as connection:
        rows = connection.execute("SELECT * FROM diet_plans ORDER BY name").fetchall()
    return [row_to_plan(row) for row in rows]


def find_patient(patient_id: str | None) -> dict[str, Any] | None:
    if not patient_id:
        return None
    with get_connection() as connection:
        row = connection.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()
    return row_to_patient(row) if row else None


def create_meal_record(payload: dict[str, Any]) -> dict[str, Any]:
    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO meals (
                user_id, patient_id, mode, meal_type, file_name, detected_foods_json, nutrition_json,
                score, status, alerts_json, recommendations_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload["user_id"],
                payload["patient_id"],
                payload["mode"],
                payload["meal_type"],
                payload["file_name"],
                json.dumps(payload["detected_foods"]),
                json.dumps(payload["nutrition"]),
                payload["score"],
                payload["status"],
                json.dumps(payload["alerts"]),
                json.dumps(payload["recommendations"]),
                payload["created_at"],
            ),
        )
        meal_id = cursor.lastrowid
        row = connection.execute("SELECT * FROM meals WHERE id = ?", (meal_id,)).fetchone()
    return row_to_meal(row)


def list_meals(limit: int = 12) -> list[dict[str, Any]]:
    with get_connection() as connection:
        rows = connection.execute("SELECT * FROM meals ORDER BY datetime(created_at) DESC, id DESC LIMIT ?", (limit,)).fetchall()
    return [row_to_meal(row) for row in rows]


def meal_summary() -> dict[str, Any]:
    meals = list_meals(limit=100)
    hospital_meals = [meal for meal in meals if meal["mode"] == "hospital"]
    average_score = round(sum(meal["score"] for meal in meals) / len(meals), 1) if meals else 0
    high_alerts = sum(1 for meal in meals if meal["alerts"])
    return {
        "total_meals": len(meals),
        "hospital_meals": len(hospital_meals),
        "average_score": average_score,
        "flagged_meals": high_alerts,
    }


def build_report_snapshot() -> dict[str, Any]:
    meals = list_meals(limit=30)
    patients = list_patients()
    plans = list_diet_plans()
    summary = meal_summary()
    condition_counts: dict[str, int] = {}
    for patient in patients:
        condition_counts[patient["condition"]] = condition_counts.get(patient["condition"], 0) + 1
    return {
        "summary": summary,
        "condition_mix": condition_counts,
        "plans": plans,
        "recent_meals": meals[:6],
    }


def food_recommendations() -> list[dict[str, Any]]:
    low_sodium = [food["name"] for food in FOOD_CATALOG if food["nutrition"]["sodium"] <= 200]
    recovery = [food["name"] for food in FOOD_CATALOG if "recovery" in food["recommended_for"]]
    diabetes_safe = [food["name"] for food in FOOD_CATALOG if "diabetes" in food["recommended_for"]]
    return [
        {"title": "Low sodium substitutes", "items": low_sodium[:4]},
        {"title": "Recovery-support meals", "items": recovery[:4]},
        {"title": "Diabetes-friendly picks", "items": diabetes_safe[:4]},
    ]
