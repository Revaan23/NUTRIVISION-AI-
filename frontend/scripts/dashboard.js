import { currentUserId, ensureSession, fetchJson, makeListCard, renderLineChart, renderList, renderMetricCards, renderUserContext, titleCase } from "./shared.js";

ensureSession();

const bootstrap = await fetchJson("/api/bootstrap");
renderUserContext(bootstrap.users);

async function loadDashboard() {
  const userId = currentUserId(bootstrap.users);
  const dashboard = await fetchJson(`/api/users/${userId}/dashboard`);
  const recommendations = await fetchJson(`/api/users/${userId}/recommendations`);

  document.querySelector("#welcome-title").textContent = `Hello ${dashboard.welcome_name}, here is your smart nutrition dashboard`;
  document.querySelector("#welcome-subtitle").textContent = dashboard.goal;

  renderMetricCards(document.querySelector("#summary-cards"), dashboard.summary_cards);
  renderList(document.querySelector("#daily-focus"), recommendations.suggestions, (item) => makeListCard("Suggestion", item));

  renderList(document.querySelector("#macro-cards"), dashboard.macro_cards, (item) => {
    const percent = Math.min(100, Math.round((item.value / item.target) * 100));
    const card = document.createElement("article");
    card.className = "list-card";
    card.innerHTML = `<strong>${item.label}</strong><div class="row"><span>${item.value} g</span><span class="subtle">${percent}%</span></div><div class="progress"><span style="width:${percent}%"></span></div>`;
    return card;
  });

  document.querySelector("#calorie-ring-card").innerHTML = `
    <small>Daily Goal vs Intake</small>
    <strong>${dashboard.calorie_ring.consumed} / ${dashboard.calorie_ring.target} kcal</strong>
    <div class="progress"><span style="width:${dashboard.calorie_ring.percent}%"></span></div>
    <div class="subtle">${dashboard.calorie_ring.remaining} kcal remaining today</div>
  `;

  const hydrationPercent = Math.min(100, Math.round((dashboard.hydration.consumed / dashboard.hydration.target) * 100));
  document.querySelector("#hydration-card").innerHTML = `
    <small>Hydration Tracker</small>
    <strong>${dashboard.hydration.consumed} / ${dashboard.hydration.target} glasses</strong>
    <div class="progress"><span style="width:${hydrationPercent}%"></span></div>
    <div class="subtle">Hydration history: ${dashboard.hydration.history.join(" • ")}</div>
  `;

  renderList(document.querySelector("#meal-breakdown"), dashboard.meal_breakdown, (item) =>
    makeListCard(titleCase(item.meal_type), `${item.calories} kcal across ${item.count} log(s)`, item.foods || "No foods logged")
  );

  renderList(document.querySelector("#recent-meals"), dashboard.meal_cards, (meal) =>
    makeListCard(
      `${titleCase(meal.meal_type)} - ${meal.detected_foods.join(", ")}`,
      `${meal.nutrition.calories} kcal • Score ${meal.score}`,
      meal.recommendations[0] ?? ""
    )
  );

  renderList(document.querySelector("#alerts-list"), dashboard.alerts, (item) => makeListCard("Alert", item));

  renderMetricCards(document.querySelector("#body-metrics"), [
    { label: "BMI", value: dashboard.body_metrics.bmi, suffix: "" },
    { label: "TDEE", value: dashboard.body_metrics.tdee, suffix: "kcal" },
    { label: "Target Weight", value: dashboard.goal_setup.target_weight, suffix: "kg" },
    { label: "Goal Mode", value: titleCase(dashboard.goal_setup.goal_type), suffix: "" },
  ]);

  renderList(document.querySelector("#progress-insights"), [
    `Estimated BMI: ${dashboard.body_metrics.bmi} with TDEE around ${dashboard.body_metrics.tdee} kcal.`,
    `Goal setup: ${titleCase(dashboard.goal_setup.direction)} toward ${dashboard.goal_setup.target_weight} kg.`,
    `Daily calorie target is ${dashboard.goal_setup.daily_target} kcal with ${dashboard.goal_setup.remaining_weight} kg remaining to the target.`,
  ], (item) => makeListCard("Insight", item));

  renderLineChart(
    "progress-chart",
    dashboard.fitness.weight_history.map((value) => value * 2),
    dashboard.fitness.steps_history.map((value) => value / 200)
  );
}

document.querySelector("#user-select").addEventListener("change", loadDashboard);

document.querySelector("#chat-button").addEventListener("click", async () => {
  const userId = currentUserId(bootstrap.users);
  const message = document.querySelector("#chat-input").value;
  const data = await fetchJson("/api/chatbot", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ user_id: userId, message }),
  });
  document.querySelector("#chat-reply").textContent = data.reply;
});

await loadDashboard();
