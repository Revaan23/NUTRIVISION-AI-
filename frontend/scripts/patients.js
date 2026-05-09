import { fetchJson, makeListCard, renderLineChart, renderList, renderTrendCards, renderUserContext, titleCase } from "./shared.js";

const bootstrap = await fetchJson("/api/bootstrap");
const report = await fetchJson("/api/reports");
renderUserContext(bootstrap.users);

renderTrendCards(document.querySelector("#patient-summary"), [
  { label: "Active patients", value: String(bootstrap.patients.length) },
  { label: "Diet plans", value: String(bootstrap.diet_plans.length) },
  { label: "Tracked meals", value: String(report.summary.total_meals) },
  { label: "Flagged cases", value: String(report.summary.flagged_meals) },
]);

renderList(document.querySelector("#patients-list"), bootstrap.patients, (patient) =>
  makeListCard(
    `${patient.name} • ${titleCase(patient.condition)}`,
    `${patient.ward} ward • ${patient.diet_plan}`,
    `Targets: Calories ${patient.targets.calories}, Protein ${patient.targets.protein}, Sodium ${patient.targets.sodium}`
  )
);

renderList(
  document.querySelector("#patient-history"),
  bootstrap.meal_history.filter((meal) => meal.patient_id).slice(0, 6),
  (meal) => makeListCard(
    `${titleCase(meal.meal_type)} • ${meal.status}`,
    `${meal.detected_foods.join(", ")} • ${meal.created_at.replace("T", " ").slice(0, 16)}`,
    `Score ${meal.score}`
  )
);

renderLineChart("patients-chart", [40, 52, 48, 61], [24, 33, 30, 38]);
