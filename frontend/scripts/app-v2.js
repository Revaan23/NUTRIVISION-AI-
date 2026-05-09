const state = {
  mode: "general",
  foods: [],
  patients: [],
  users: [],
  plans: [],
  history: [],
  recommendationGroups: [],
  selectedFoods: new Set(),
  fileName: "",
  activeUserId: "",
};

const modeButtons = document.querySelectorAll(".mode-btn");
const patientWrapper = document.querySelector("#patient-wrapper");
const patientSelect = document.querySelector("#patient-select");
const userSelect = document.querySelector("#user-select");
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
const detectionConfidence = document.querySelector("#detection-confidence");
const macroGrid = document.querySelector("#macro-grid");
const statusPill = document.querySelector("#status-pill");
const complianceTitle = document.querySelector("#compliance-title");
const complianceScore = document.querySelector("#compliance-score");
const alerts = document.querySelector("#alerts");
const recommendations = document.querySelector("#recommendations");
const substitutions = document.querySelector("#substitutions");
const timeline = document.querySelector("#timeline");
const patientBoard = document.querySelector("#patient-board");
const dietPlanBoard = document.querySelector("#diet-plan-board");
const mealHistory = document.querySelector("#meal-history");
const recommendationGroups = document.querySelector("#recommendation-groups");
const reportSummary = document.querySelector("#report-summary");
const activeRoleName = document.querySelector("#active-role-name");
const activeRoleGoal = document.querySelector("#active-role-goal");
const currentFocus = document.querySelector("#current-focus");

const metrics = [
  { key: "calories", unit: "kcal" },
  { key: "protein", unit: "g" },
  { key: "carbs", unit: "g" },
  { key: "fat", unit: "g" },
  { key: "fiber", unit: "g" },
  { key: "sugar", unit: "g" },
];

const titleCase = (value) => value.replace(/_/g, " ").replace(/\b\w/g, (char) => char.toUpperCase());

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

function activeUser() {
  return state.users.find((user) => user.id === state.activeUserId) ?? state.users[0];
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
    option.textContent = `${patient.name} - ${titleCase(patient.condition)}`;
    patientSelect.appendChild(option);
  });
}

function renderUsers() {
  userSelect.innerHTML = "";
  state.users.forEach((user) => {
    const option = document.createElement("option");
    option.value = user.id;
    option.textContent = `${user.name} - ${titleCase(user.role)}`;
    userSelect.appendChild(option);
  });
  userSelect.value = state.activeUserId;
  syncRoleCard();
}

function syncRoleCard() {
  const user = activeUser();
  if (!user) {
    return;
  }
  activeRoleName.textContent = `${titleCase(user.role)} workspace`;
  activeRoleGoal.textContent = user.goal;
  currentFocus.textContent = user.department;
}

function setMode(mode) {
  state.mode = mode;
  patientWrapper.classList.toggle("hidden", mode !== "hospital");
  modeButtons.forEach((button) => button.classList.toggle("active", button.dataset.mode === mode));
}

function renderOverview(overview) {
  document.querySelector("#hero-score").textContent = overview.activity[2].value;
  renderList(activityStats, overview.activity, (item) => {
    const card = document.createElement("div");
    card.className = "metric-pill";
    card.innerHTML = `<span>${item.label}</span><strong>${item.value}</strong>`;
    return card;
  });
}

function renderDashboard(dashboard) {
  renderList(trendCards, dashboard.trends, (item) => {
    const card = document.createElement("article");
    card.className = "trend-card";
    card.innerHTML = `<span>${item.label}</span><strong>${item.value}</strong>`;
    return card;
  });

  renderList(eventFeed, dashboard.events, (item) => {
    const card = document.createElement("article");
    card.className = "event-item";
    card.innerHTML = `<strong>${item.title}</strong><span>${item.time} - ${item.patient}</span><div class="event-tag">${item.status}</div>`;
    return card;
  });
}

function renderPatientsBoard() {
  renderList(patientBoard, state.patients, (patient) => {
    const macroText = Object.entries(patient.targets)
      .slice(0, 3)
      .map(([key, value]) => `${titleCase(key)} ${value}`)
      .join(" | ");
    return makeCard(
      `${patient.name} - ${titleCase(patient.condition)}`,
      `${patient.ward} ward - ${patient.diet_plan}`,
      `Restrictions: ${patient.restrictions.join(", ")} | Targets: ${macroText}`
    );
  });
}

function renderPlans() {
  renderList(dietPlanBoard, state.plans, (plan) =>
    makeCard(
      `${plan.name} - ${titleCase(plan.condition)}`,
      `${plan.summary} ${plan.meal_pattern}`,
      `Focus: ${plan.focus_nutrients.join(", ")} | Avoid: ${plan.avoid.join(", ")}`
    )
  );
}

function renderHistory() {
  renderList(mealHistory, state.history.slice(0, 8), (meal) => {
    const foods = meal.detected_foods.join(", ");
    return makeCard(
      `${titleCase(meal.meal_type)} - ${meal.status}`,
      `${meal.created_at.replace("T", " ").slice(0, 16)} | ${foods}`,
      `Score ${meal.score} | Mode: ${titleCase(meal.mode)}`
    );
  });
}

function renderRecommendations() {
  renderList(recommendationGroups, state.recommendationGroups, (group) =>
    makeCard(group.title, group.items.join(", "))
  );
}

function renderReportSummary(report) {
  const summary = report.summary;
  const conditionMix = Object.entries(report.condition_mix)
    .map(([condition, count]) => `${titleCase(condition)} ${count}`)
    .join(" | ");
  renderList(
    reportSummary,
    [
      { title: "Tracked meal summary", detail: `Meals ${summary.total_meals}, hospital ${summary.hospital_meals}, flagged ${summary.flagged_meals}`, extra: `Average score ${summary.average_score}` },
      { title: "Condition mix", detail: conditionMix, extra: "Based on active patient registry" },
      { title: "Plan coverage", detail: `${report.plans.length} care plans ready for assignment`, extra: "Use this for doctor and dietitian review" },
    ],
    (item) => makeCard(item.title, item.detail, item.extra)
  );
}

async function loadInitialData() {
  const [overviewRes, bootstrapRes, dashboardRes] = await Promise.all([
    fetch("/api/overview"),
    fetch("/api/bootstrap"),
    fetch("/api/dashboard"),
  ]);
  const overview = await overviewRes.json();
  const bootstrap = await bootstrapRes.json();
  const dashboard = await dashboardRes.json();

  state.foods = bootstrap.foods;
  state.patients = bootstrap.patients;
  state.users = bootstrap.users;
  state.plans = bootstrap.diet_plans;
  state.history = bootstrap.meal_history;
  state.recommendationGroups = bootstrap.recommendation_groups;
  state.activeUserId = state.users[0]?.id ?? "";

  renderOverview(overview);
  renderDashboard(dashboard);
  renderFoodChips();
  renderPatients();
  renderUsers();
  renderPatientsBoard();
  renderPlans();
  renderHistory();
  renderRecommendations();
  renderReportSummary(bootstrap.reports);
}

function renderResult(data) {
  statusPill.textContent = state.mode === "hospital" ? "Hospital review complete" : "General nutrition complete";
  complianceTitle.textContent = data.compliance.status;
  complianceScore.textContent = data.compliance.score;

  renderList(detectedFoods, data.detected_foods, (food) =>
    makeCard(food.name, `${titleCase(food.category)} - ${food.cuisine}`, `Recommended for ${food.recommended_for.join(", ")}`)
  );
  renderList(detectionConfidence, data.detections, (item) =>
    makeCard(item.name, `Confidence ${(item.confidence * 100).toFixed(0)}%`, item.reason)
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
  renderList(substitutions, data.substitutions, (item) => makeCard("Substitution", item));
  renderList(insightsPanel, data.insights, (item) => makeCard("Insight", item));
  renderList(timeline, data.timeline, (item) => makeCard(item.label, item.detail));

  state.history.unshift(data.saved_meal);
  renderHistory();
}

async function refreshSecondaryPanels() {
  const [dashboardRes, historyRes, reportRes] = await Promise.all([
    fetch("/api/dashboard"),
    fetch("/api/history"),
    fetch("/api/reports"),
  ]);
  renderDashboard(await dashboardRes.json());
  state.history = (await historyRes.json()).meals;
  renderHistory();
  renderReportSummary(await reportRes.json());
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
      user_id: state.activeUserId,
      selections: Array.from(state.selectedFoods).map((foodId) => ({ food_id: foodId, portion_multiplier: 1 })),
    };
    const response = await fetch("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await response.json();
    renderResult(data);
    await refreshSecondaryPanels();
  } finally {
    analyzeButton.disabled = false;
    analyzeButton.textContent = "Analyze meal";
  }
}

modeButtons.forEach((button) => button.addEventListener("click", () => setMode(button.dataset.mode)));

userSelect.addEventListener("change", (event) => {
  state.activeUserId = event.target.value;
  syncRoleCard();
});

fileInput.addEventListener("change", (event) => {
  const file = event.target.files?.[0];
  state.fileName = file?.name ?? "";
  fileNameLabel.textContent = state.fileName || "No image selected yet";
});

analyzeButton.addEventListener("click", analyzeMeal);

loadInitialData().catch(() => {
  statusPill.textContent = "API unavailable";
});
