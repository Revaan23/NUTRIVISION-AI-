import { currentUserId, ensureSession, fetchJson, makeListCard, renderList, renderMetricCards, renderUserContext } from "./shared.js";

ensureSession();

const bootstrap = await fetchJson("/api/bootstrap");
renderUserContext(bootstrap.users);

async function loadPlans() {
  const userId = currentUserId(bootstrap.users);
  const recommendations = await fetchJson(`/api/users/${userId}/recommendations`);

  renderMetricCards(document.querySelector("#plan-summary"), [
    { label: "Active plans", value: bootstrap.diet_plans.length, suffix: "" },
    { label: "Goal type", value: recommendations.goal_type, suffix: "" },
    { label: "AI tips", value: recommendations.suggestions.length, suffix: "" },
    { label: "Future modules", value: bootstrap.extension.items.length, suffix: "" },
  ]);

  renderList(document.querySelector("#plans-list"), bootstrap.diet_plans, (plan) =>
    makeListCard(plan.name, plan.summary, `Focus: ${plan.focus.join(", ")} • Avoid: ${plan.avoid.join(", ")}`)
  );

  renderList(document.querySelector("#tips-list"), recommendations.swaps, (item) =>
    makeListCard(item.title, item.detail)
  );

  renderList(document.querySelector("#extension-list"), bootstrap.extension.items, (item) =>
    makeListCard("Future extension", item)
  );
}

document.querySelector("#user-select").addEventListener("change", loadPlans);
await loadPlans();
