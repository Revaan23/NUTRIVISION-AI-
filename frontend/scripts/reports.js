import { currentUserId, ensureSession, fetchJson, makeListCard, renderLineChart, renderList, renderMetricCards, renderUserContext, titleCase } from "./shared.js";

ensureSession();

const bootstrap = await fetchJson("/api/bootstrap");
renderUserContext(bootstrap.users);

async function loadReports() {
  const userId = currentUserId(bootstrap.users);
  const reports = await fetchJson(`/api/users/${userId}/reports`);

  renderMetricCards(document.querySelector("#report-cards"), [
    { label: "Calories tracked", value: reports.totals.calories, suffix: "kcal" },
    { label: "Average calories", value: reports.weekly.average_calories, suffix: "kcal" },
    { label: "On-target days", value: reports.weekly.on_target_days, suffix: "" },
    { label: "Streak", value: reports.streak, suffix: "days" },
  ]);

  renderList(document.querySelector("#history-list"), reports.recent_meals, (meal) =>
    makeListCard(
      `${titleCase(meal.meal_type)} - ${meal.detected_foods.join(", ")}`,
      `${meal.created_at.replace("T", " ").slice(0, 16)} • ${meal.nutrition.calories} kcal`,
      `Score ${meal.score}`
    )
  );

  renderList(document.querySelector("#plan-card"), [reports.plan], (plan) =>
    makeListCard(plan.name, plan.summary, `Focus: ${plan.focus.join(", ")} • Avoid: ${plan.avoid.join(", ")}`)
  );

  renderList(document.querySelector("#weekly-summary"), [
    `Average intake this period: ${reports.weekly.average_calories} kcal`,
    `On-target days: ${reports.weekly.on_target_days}`,
    `Current BMI estimate: ${reports.body_metrics.bmi}`,
  ], (item) => makeListCard("Summary", item));

  renderList(document.querySelector("#progress-summary"), [
    reports.weekly.best_day ? `Best day: ${reports.weekly.best_day.date} with ${Math.round(reports.weekly.best_day.calories)} kcal` : "No best-day insight yet.",
    reports.weekly.worst_day ? `Needs work: ${reports.weekly.worst_day.date} with ${Math.round(reports.weekly.worst_day.calories)} kcal` : "No worst-day insight yet.",
    `Weight trend points: ${reports.weight_history.join(" • ")}`,
  ], (item) => makeListCard("Insight", item));

  renderList(document.querySelector("#hydration-summary"), [
    `Hydration pattern: ${reports.water_history.join(" • ")}`,
    "Use this trend to keep water intake consistent with meals and activity.",
  ], (item) => makeListCard("Hydration", item));

  renderLineChart(
    "reports-chart",
    reports.weight_history.map((value) => value * 2),
    reports.steps_history.map((value) => value / 200)
  );
}

document.querySelector("#user-select").addEventListener("change", loadReports);
await loadReports();
