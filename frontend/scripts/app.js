const state = {
  mode: "general",
  foods: [],
  patients: [],
  selectedFoods: new Set(),
  fileName: "",
};

const modeButtons = document.querySelectorAll(".mode-btn");
const patientWrapper = document.querySelector("#patient-wrapper");
const patientSelect = document.querySelector("#patient-select");
const mealTypeSelect = document.querySelector("#meal-type");
const fileInput = document.querySelector("#meal-image");
const fileNameLabel = document.querySelector("#file-name");
const foodChips = document.querySelector("#food-chips");
const analyzeButton = document.querySelector("#analyze-btn");

const activityStats = document.querySelector("#activity-stats");
const trendCards = document.querySelector("#trend-cards");
const eventFeed = document.querySelector("#event-feed");
const insightsPanel = document.querySelector("#insights-panel");
const detectedFoods = document.querySelector("#detected-foods");
const macroGrid = document.querySelector("#macro-grid");
const statusPill = document.querySelector("#status-pill");
const complianceTitle = document.querySelector("#compliance-title");
const complianceScore = document.querySelector("#compliance-score");
const alerts = document.querySelector("#alerts");
const recommendations = document.querySelector("#recommendations");
const timeline = document.querySelector("#timeline");

const metrics = [
  { key: "calories", unit: "kcal" },
  { key: "protein", unit: "g" },
  { key: "carbs", unit: "g" },
  { key: "fat", unit: "g" },
  { key: "fiber", unit: "g" },
  { key: "sugar", unit: "g" },
];

const titleCase = (value) => value.charAt(0).toUpperCase() + value.slice(1);

function renderList(root, items, formatter) {
  root.innerHTML = "";
  items.forEach((item) => root.appendChild(formatter(item)));
}

function makeCard(title, detail, extra = "") {
  const card = document.createElement("article");
  card.className = "list-item";
  card.innerHTML = `<strong>${title}</strong><span>${detail}</span>${extra ? `<small>${extra}</small>` : ""}`;
  return card;
}

function renderFoodChips() {
  foodChips.innerHTML = "";
  state.foods.forEach((food) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = `food-chip ${state.selectedFoods.has(food.id) ? "selected" : ""}`;
    button.textContent = food.name;
    button.addEventListener("click", () => {
      if (state.selectedFoods.has(food.id)) {
        state.selectedFoods.delete(food.id);
      } else {
        state.selectedFoods.add(food.id);
      }
      renderFoodChips();
    });
    foodChips.appendChild(button);
  });
}

function renderPatients() {
  patientSelect.innerHTML = "";
  state.patients.forEach((patient) => {
    const option = document.createElement("option");
    option.value = patient.id;
    option.textContent = `${patient.name} • ${titleCase(patient.condition)}`;
    patientSelect.appendChild(option);
  });
}

function setMode(mode) {
  state.mode = mode;
  patientWrapper.classList.toggle("hidden", mode !== "hospital");
  modeButtons.forEach((button) => button.classList.toggle("active", button.dataset.mode === mode));
}

async function loadInitialData() {
  const [overviewRes, catalogRes, dashboardRes] = await Promise.all([
    fetch("/api/overview"),
    fetch("/api/catalog"),
    fetch("/api/dashboard"),
  ]);
  const overview = await overviewRes.json();
  const catalog = await catalogRes.json();
  const dashboard = await dashboardRes.json();

  document.querySelector("#hero-score").textContent = overview.activity[2].value;

  renderList(activityStats, overview.activity, (item) => {
    const card = document.createElement("div");
    card.className = "metric-pill";
    card.innerHTML = `<span>${item.label}</span><strong>${item.value}</strong>`;
    return card;
  });

  renderList(trendCards, dashboard.trends, (item) => {
    const card = document.createElement("article");
    card.className = "trend-card";
    card.innerHTML = `<span>${item.label}</span><strong>${item.value}</strong>`;
    return card;
  });

  renderList(eventFeed, dashboard.events, (item) => {
    const card = document.createElement("article");
    card.className = "event-item";
    card.innerHTML = `<strong>${item.title}</strong><span>${item.time} • ${item.patient}</span><div class="event-tag">${item.status}</div>`;
    return card;
  });

  state.foods = catalog.foods;
  state.patients = catalog.patients;
  renderFoodChips();
  renderPatients();
}

function renderResult(data) {
  statusPill.textContent = state.mode === "hospital" ? "Hospital review complete" : "General nutrition complete";
  complianceTitle.textContent = data.compliance.status;
  complianceScore.textContent = data.compliance.score;

  renderList(detectedFoods, data.detected_foods, (food) =>
    makeCard(food.name, `${food.category} • ${food.cuisine}`, `Suggested for ${food.recommended_for.join(", ")}`)
  );

  macroGrid.innerHTML = "";
  metrics.forEach((metric) => {
    const card = document.createElement("article");
    card.className = "macro-card";
    card.innerHTML = `<span>${titleCase(metric.key)}</span><strong>${data.nutrition[metric.key]} ${metric.unit}</strong>`;
    macroGrid.appendChild(card);
  });

  renderList(
    alerts,
    data.compliance.alerts.length ? data.compliance.alerts : ["No major risk alerts for this analysis."],
    (item) => makeCard("Alert", item)
  );

  renderList(recommendations, data.compliance.recommendations, (item) => makeCard("Recommendation", item));
  renderList(insightsPanel, data.insights, (item) => makeCard("Insight", item));
  renderList(timeline, data.timeline, (item) => makeCard(item.label, item.detail));
}

async function analyzeMeal() {
  analyzeButton.disabled = true;
  analyzeButton.textContent = "Analyzing...";
  try {
    const payload = {
      filename: state.fileName || null,
      meal_type: mealTypeSelect.value,
      mode: state.mode,
      patient_id: state.mode === "hospital" ? patientSelect.value : null,
      selections: Array.from(state.selectedFoods).map((foodId) => ({ food_id: foodId, portion_multiplier: 1 })),
    };
    const response = await fetch("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await response.json();
    renderResult(data);
  } finally {
    analyzeButton.disabled = false;
    analyzeButton.textContent = "Analyze meal";
  }
}

modeButtons.forEach((button) => button.addEventListener("click", () => setMode(button.dataset.mode)));

fileInput.addEventListener("change", (event) => {
  const file = event.target.files?.[0];
  state.fileName = file?.name ?? "";
  fileNameLabel.textContent = state.fileName || "No image selected yet";
});

analyzeButton.addEventListener("click", analyzeMeal);

loadInitialData().catch(() => {
  statusPill.textContent = "API unavailable";
});
