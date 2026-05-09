import { currentUserId, ensureSession, fetchJson, makeListCard, renderList, renderUserContext, titleCase } from "./shared.js";

ensureSession();

const bootstrap = await fetchJson("/api/bootstrap");
renderUserContext(bootstrap.users);

const selectedFoods = new Set();
const preview = document.querySelector("#image-preview");
const voiceInput = document.querySelector("#voice-input");
const statusTag = document.querySelector("#analysis-status");
let imageBase64 = null;
let imageReadyPromise = Promise.resolve();

function setStatus(text) {
  statusTag.textContent = text;
}

document.querySelector("#meal-image").addEventListener("change", (event) => {
  const file = event.target.files?.[0];
  document.querySelector("#file-name").textContent = file?.name || "No image selected yet";
  if (!file) {
    preview.classList.add("view-hidden");
    preview.removeAttribute("src");
    imageBase64 = null;
    imageReadyPromise = Promise.resolve();
    return;
  }

  preview.src = URL.createObjectURL(file);
  preview.classList.remove("view-hidden");
  setStatus("Preparing image...");
  imageReadyPromise = new Promise((resolve) => {
    const reader = new FileReader();
    reader.onload = () => {
      imageBase64 = reader.result;
      setStatus("Ready");
      resolve();
    };
    reader.onerror = () => {
      imageBase64 = null;
      setStatus("Image read failed");
      resolve();
    };
    reader.readAsDataURL(file);
  });
});

bootstrap.foods.forEach((food) => {
  const button = document.createElement("button");
  button.type = "button";
  button.className = "food-chip";
  button.innerHTML = `<span class="chip-icon">${food.name.slice(0, 1)}</span><span>${food.name}</span>`;
  button.addEventListener("click", () => {
    if (selectedFoods.has(food.id)) {
      selectedFoods.delete(food.id);
      button.classList.remove("selected");
    } else {
      selectedFoods.add(food.id);
      button.classList.add("selected");
    }
  });
  document.querySelector("#food-chips").appendChild(button);
});

function renderNutritionResult(data) {
  setStatus("Processed");
  document.querySelector("#score-tag").textContent = `${data.score ?? 0}/100`;

  const detections = data.detections?.length ? data.detections : data.detected_foods || [];
  renderList(document.querySelector("#detection-list"), detections, (item) => {
    const title = item.name || item.label || "Detected item";
    const detail = item.confidence !== undefined ? `Confidence ${(item.confidence * 100).toFixed(0)}%` : `${item.nutrition?.calories ?? "--"} kcal`;
    return makeListCard(title, detail, item.reason || item.cuisine || "Matched against the NutriVision food catalog.");
  });

  const macroGrid = document.querySelector("#macro-grid");
  macroGrid.innerHTML = "";
  if (data.nutrition && Object.keys(data.nutrition).length) {
    ["calories", "protein", "carbs", "fat", "fiber", "sugar", "sodium", "potassium"].forEach((key) => {
      const card = document.createElement("article");
      card.className = "metric-card";
      card.innerHTML = `<small>${titleCase(key)}</small><strong>${data.nutrition[key]}</strong>`;
      macroGrid.appendChild(card);
    });
  } else {
    macroGrid.innerHTML = `<div class="empty-note">Nutrition could not be calculated. Try a clearer food photo, manual entry, or a supported barcode.</div>`;
  }

  renderList(document.querySelector("#alerts-list"), data.alerts?.length ? data.alerts : ["No major nutrition alerts for this meal."], (item) =>
    makeListCard("Alert", item)
  );
  renderList(document.querySelector("#recommendations-list"), [...(data.recommendations || []), ...(data.substitutions || [])], (item) =>
    makeListCard("Suggestion", item)
  );
  renderList(document.querySelector("#timeline-list"), data.timeline || [], (item) => {
    const card = document.createElement("article");
    card.className = "timeline-step";
    card.innerHTML = `<strong>${item.label}</strong><div class="subtle">${item.detail}</div>`;
    return card;
  });
}

async function postJson(url, body, pendingLabel) {
  setStatus(pendingLabel);
  const data = await fetchJson(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  renderNutritionResult(data);
}

document.querySelector("#analyze-button").addEventListener("click", async () => {
  await imageReadyPromise;
  const file = document.querySelector("#meal-image").files?.[0];
  await postJson(
    "/api/analyze",
    {
      user_id: currentUserId(bootstrap.users),
      filename: file?.name || null,
      image_base64: imageBase64,
      meal_type: document.querySelector("#meal-type").value,
      selections: Array.from(selectedFoods).map((foodId) => ({ food_id: foodId, portion_multiplier: 1 })),
    },
    "Analyzing image..."
  );
});

document.querySelector("#manual-button").addEventListener("click", async () => {
  await postJson(
    "/api/food/manual-entry",
    {
      user_id: currentUserId(bootstrap.users),
      description: document.querySelector("#manual-input").value || "roti dal salad",
      meal_type: document.querySelector("#meal-type").value,
    },
    "Parsing text..."
  );
});

document.querySelector("#voice-button").addEventListener("click", async () => {
  await postJson(
    "/api/food/voice-entry",
    {
      user_id: currentUserId(bootstrap.users),
      transcript: document.querySelector("#voice-input").value || "I ate oats porridge and fruit",
      meal_type: document.querySelector("#meal-type").value,
    },
    "Parsing voice..."
  );
});

const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
if (SpeechRecognition) {
  const recognition = new SpeechRecognition();
  recognition.lang = "en-IN";
  recognition.interimResults = false;
  recognition.maxAlternatives = 1;

  document.querySelector("#voice-capture-button").addEventListener("click", () => {
    setStatus("Listening...");
    recognition.start();
  });

  recognition.addEventListener("result", (event) => {
    voiceInput.value = event.results[0][0].transcript;
    setStatus("Voice captured");
  });

  recognition.addEventListener("error", () => {
    setStatus("Voice capture unavailable");
  });
} else {
  document.querySelector("#voice-capture-button").disabled = true;
  document.querySelector("#voice-capture-button").textContent = "Mic unsupported";
}

document.querySelector("#barcode-button").addEventListener("click", async () => {
  setStatus("Looking up barcode...");
  const code = document.querySelector("#barcode-input").value || "8901234567890";
  const data = await fetchJson(`/api/barcode/${code}`);
  if (!data.found) {
    setStatus("No match");
    renderList(document.querySelector("#detection-list"), [{ title: "Barcode not found" }], (item) =>
      makeListCard(item.title, "Try another supported barcode.")
    );
    return;
  }
  renderNutritionResult(data);
});
