from __future__ import annotations

import base64
import io
from functools import lru_cache
from pathlib import Path
from typing import Any

import torch
from PIL import Image
from transformers import CLIPModel, CLIPProcessor
from torchvision.models import ResNet18_Weights, resnet18

from .catalog import FOOD_CATALOG
from .rules import TEXT_ALIASES

MODEL_DIR = Path(__file__).resolve().parent / "data" / "models" / "clip-vit-base-patch32"

NON_FOOD_KEYWORDS = {
    "screen",
    "monitor",
    "desktop computer",
    "laptop",
    "notebook",
    "television",
    "web site",
    "mouse",
    "keyboard",
    "remote control",
    "cellular telephone",
}

GENERIC_FOOD_CATEGORIES = {
    "rice_dish": [
        "a rice-based Indian meal",
        "a spiced rice dish on a plate",
        "a biryani or pulao style rice plate",
    ],
    "flatbread_meal": [
        "an Indian flatbread meal with curry or dal",
        "a roti or chapati meal on a plate",
        "a layered parotta or paratha flatbread on a banana leaf or plate",
    ],
    "breakfast_plate": [
        "a South Indian breakfast plate",
        "a dosa, idli, or upma breakfast dish",
    ],
    "salad_bowl": [
        "a vegetable salad bowl",
        "a healthy low-calorie salad meal",
    ],
    "soup_bowl": [
        "a bowl of soup",
        "a vegetable soup meal",
    ],
    "snack_wrap": [
        "a handheld wrap or roll snack",
        "a paneer or protein wrap",
    ],
    "fruit_serving": [
        "a fresh fruit bowl",
        "a serving of cut fruit",
    ],
}

NON_FOOD_PROMPTS = [
    "a screenshot of a website dashboard",
    "a mobile app interface on a screen",
    "a computer monitor with charts",
    "a phone or laptop screen",
    "a document or poster",
]

GENERIC_CATEGORY_NAMES = {
    "rice_dish": "Rice-Based Dish",
    "flatbread_meal": "Flatbread Meal",
    "breakfast_plate": "Breakfast Plate",
    "salad_bowl": "Salad Bowl",
    "soup_bowl": "Soup Bowl",
    "snack_wrap": "Wrap or Roll",
    "fruit_serving": "Fruit Serving",
}


@lru_cache(maxsize=1)
def load_classifier():
    weights = ResNet18_Weights.DEFAULT
    model = resnet18(weights=weights)
    model.eval()
    return model, weights.transforms(), weights.meta["categories"]


def _food_prompt_variants(food: dict[str, Any]) -> list[str]:
    aliases = TEXT_ALIASES.get(food["id"], [])[:4]
    base = [
        f"a food photo of {food['name']}",
        f"an Indian meal of {food['name']}",
        f"a {food['cuisine'].lower()} dish showing {', '.join(food['tags'][:4])}",
    ]
    base.extend(f"a food photo of {alias}" for alias in aliases if alias.lower() != food["name"].lower())
    return base


@lru_cache(maxsize=1)
def load_clip():
    model = CLIPModel.from_pretrained(MODEL_DIR)
    processor = CLIPProcessor.from_pretrained(MODEL_DIR)
    model.eval()

    prompt_entries: list[dict[str, str]] = []
    for food in FOOD_CATALOG:
        for prompt in _food_prompt_variants(food):
            prompt_entries.append({"type": "food", "food_id": food["id"], "label": food["name"], "text": prompt})
    for category_id, prompts in GENERIC_FOOD_CATEGORIES.items():
        for prompt in prompts:
            prompt_entries.append({"type": "category", "category_id": category_id, "label": GENERIC_CATEGORY_NAMES[category_id], "text": prompt})
    for prompt in NON_FOOD_PROMPTS:
        prompt_entries.append({"type": "non_food", "label": prompt, "text": prompt})

    return model, processor, prompt_entries


def decode_image(image_base64: str) -> Image.Image:
    if "," in image_base64:
        image_base64 = image_base64.split(",", 1)[1]
    raw = base64.b64decode(image_base64)
    return Image.open(io.BytesIO(raw)).convert("RGB")


def find_food(food_id: str) -> dict[str, Any] | None:
    return next((food for food in FOOD_CATALOG if food["id"] == food_id), None)


def _top_grouped_scores(entries: list[dict[str, str]], probs: list[float], entry_type: str, key_name: str) -> list[dict[str, Any]]:
    grouped: dict[str, dict[str, Any]] = {}
    for entry, prob in zip(entries, probs):
        if entry["type"] != entry_type:
            continue
        key = entry[key_name]
        current = grouped.get(key)
        if current is None or prob > current["confidence"]:
            grouped[key] = {
                "id": key,
                "label": entry["label"],
                "confidence": float(prob),
                "prompt": entry["text"],
            }
    return sorted(grouped.values(), key=lambda item: item["confidence"], reverse=True)


def _classify_with_clip(image: Image.Image) -> dict[str, Any]:
    model, processor, prompt_entries = load_clip()
    inputs = processor(text=[entry["text"] for entry in prompt_entries], images=image, return_tensors="pt", padding=True)

    with torch.inference_mode():
        outputs = model(**inputs)
        probs = torch.nn.functional.softmax(outputs.logits_per_image[0], dim=0).tolist()

    food_scores = _top_grouped_scores(prompt_entries, probs, "food", "food_id")
    category_scores = _top_grouped_scores(prompt_entries, probs, "category", "category_id")
    non_food_scores = [prob for entry, prob in zip(prompt_entries, probs) if entry["type"] == "non_food"]

    top_food = food_scores[0] if food_scores else None
    second_food = food_scores[1] if len(food_scores) > 1 else None
    top_category = category_scores[0] if category_scores else None
    top_non_food = max(non_food_scores) if non_food_scores else 0.0

    labels = [
        {
            "label": item["label"],
            "confidence": round(item["confidence"], 4),
            "reason": "Closest known dish in the NutriVision visual catalog.",
        }
        for item in food_scores[:5]
    ]
    category_labels = [
        {
            "label": item["label"],
            "confidence": round(item["confidence"], 4),
            "reason": "Broader visual meal category detected from the image.",
        }
        for item in category_scores[:3]
    ]
    matched_foods = [find_food(item["id"]) for item in food_scores[:3]]
    matched_foods = [food for food in matched_foods if food]

    if top_non_food >= 0.45:
        return {
            "kind": "non_food",
            "labels": labels,
            "category_labels": category_labels,
            "matched_foods": [],
            "message": "This image looks more like a screen, document, or non-meal scene than a food plate.",
        }

    if top_food and top_food["confidence"] >= 0.58 and (not second_food or top_food["confidence"] - second_food["confidence"] >= 0.16):
        return {
            "kind": "food",
            "labels": labels,
            "category_labels": category_labels,
            "matched_foods": matched_foods,
            "message": f"Image-based food matching completed. Best visual match: {top_food['label']}.",
        }

    if top_food and top_food["confidence"] >= 0.12:
        category_text = top_category["label"].lower() if top_category else "prepared dish"
        return {
            "kind": "uncertain_food",
            "labels": labels,
            "category_labels": category_labels,
            "matched_foods": matched_foods,
            "message": f"The model sees a food image and it looks like a {category_text}, but it cannot confidently name the exact dish.",
        }

    return {
        "kind": "uncertain",
        "labels": labels,
        "category_labels": category_labels,
        "matched_foods": [],
        "message": "The local vision model could not confidently understand this meal image.",
    }


def classify_image(image_base64: str) -> dict[str, Any]:
    image = decode_image(image_base64)
    try:
        return _classify_with_clip(image)
    except Exception:
        pass

    model, preprocess, categories = load_classifier()
    tensor = preprocess(image).unsqueeze(0)

    with torch.inference_mode():
        logits = model(tensor)
        probs = torch.nn.functional.softmax(logits, dim=1)[0]
        top_probs, top_indices = torch.topk(probs, k=5)

    labels = [{"label": categories[idx], "confidence": round(prob, 4)} for prob, idx in zip(top_probs.tolist(), top_indices.tolist())]
    top_label = labels[0]["label"].lower()

    if any(keyword in top_label for keyword in NON_FOOD_KEYWORDS):
        return {
            "kind": "non_food",
            "labels": labels,
            "category_labels": [],
            "matched_foods": [],
            "message": "This image looks like a screen or non-food object, not a meal photo.",
        }

    return {
        "kind": "uncertain_food",
        "labels": labels,
        "category_labels": [],
        "matched_foods": [],
        "message": "The fallback image classifier sees a food-like object but cannot identify the exact dish.",
    }
