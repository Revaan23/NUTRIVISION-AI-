# NutriVision Tracker

NutriVision Tracker is a normal-user-first AI-powered nutrition monitoring system for tracking daily food intake, calories, macros, hydration, and health goals.

## Current scope

- Dashboard for calorie, macro, steps, hydration, and AI coach insights
- Food analysis screen with image, manual, voice, and barcode entry
- Goal-based diet plans and recommendation tips
- Reports for meal history, progress tracking, and current plan summary
- Profile screen for personal health context and targets
- Future extension note for a patient and disease-based hospital system

## Tech stack

- Frontend: HTML, CSS, JavaScript
- Backend: FastAPI
- Storage: local JSON data store

## Run locally

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
uvicorn backend.app.main:app --reload
```

Open:

- [http://127.0.0.1:8000/dashboard](http://127.0.0.1:8000/dashboard)

## Screens

- `/dashboard` for the main user dashboard
- `/analyze` for food input and nutrition analysis
- `/plans` for goal-based diet plans
- `/reports` for progress and meal history
- `/profile` for user health details

## Demo credentials

- `user@nutrivision.app` / `user123`
- `nila@nutrivision.app` / `nila123`

## Supported input methods

- Image upload
- Manual food entry
- Voice-style text input
- Barcode lookup

## Notes

- Image recognition is still demo-assisted, not a trained production vision model yet
- Barcode lookup uses sample packaged-food data
- Chatbot responses are rule-based for now
- Patient and disease-based hospital tracking is intentionally kept as a future extension
