import { currentUserId, ensureSession, fetchJson, makeListCard, renderList, renderMetricCards, renderUserContext, titleCase } from "./shared.js";

ensureSession();

const bootstrap = await fetchJson("/api/bootstrap");
renderUserContext(bootstrap.users);

function calculateMetrics(profile) {
  const heightM = profile.height / 100;
  const bmi = heightM ? (profile.weight / (heightM * heightM)).toFixed(1) : "0.0";
  return {
    bmi,
    targetWeight: profile.target_weight ?? profile.weight,
    weightGap: Math.abs(profile.weight - (profile.target_weight ?? profile.weight)).toFixed(1),
  };
}

async function loadProfile() {
  const userId = currentUserId(bootstrap.users);
  const profileData = await fetchJson(`/api/users/${userId}/profile`);
  const extension = await fetchJson("/api/extension");
  const dashboard = await fetchJson(`/api/users/${userId}/dashboard`);
  const metrics = calculateMetrics(profileData.profile);

  renderMetricCards(document.querySelector("#profile-highlights"), [
    { label: "Age", value: profileData.profile.age, suffix: "" },
    { label: "Weight", value: profileData.profile.weight, suffix: "kg" },
    { label: "Height", value: profileData.profile.height, suffix: "cm" },
    { label: "BMI", value: metrics.bmi, suffix: "" },
  ]);

  renderList(document.querySelector("#medical-context"), profileData.profile.medical_conditions.length ? profileData.profile.medical_conditions : ["No active medical conditions stored."], (item) =>
    makeListCard("Condition", item)
  );

  renderList(document.querySelector("#onboarding-details"), [
    { title: "Name", detail: profileData.user.name },
    { title: "Age", detail: `${profileData.profile.age} years` },
    { title: "Sex", detail: profileData.profile.sex || "Not set" },
    { title: "Diet type", detail: profileData.profile.diet_type },
    { title: "Activity level", detail: titleCase(profileData.profile.activity_level) },
  ], (item) => makeListCard(item.title, item.detail));

  renderList(document.querySelector("#body-metric-cards"), [
    `BMI: ${metrics.bmi}`,
    `TDEE: ${dashboard.body_metrics.tdee} kcal`,
    `BMR: ${dashboard.body_metrics.bmr} kcal`,
    `Hydration target: ${profileData.profile.hydration_target || 8} glasses`,
  ], (item) => makeListCard("Metric", item));

  renderList(document.querySelector("#goal-setup"), [
    { title: "Goal type", detail: titleCase(profileData.profile.goal_type) },
    { title: "Starting weight", detail: `${profileData.profile.starting_weight ?? profileData.profile.weight} kg` },
    { title: "Target weight", detail: `${metrics.targetWeight} kg` },
    { title: "Weight gap", detail: `${metrics.weightGap} kg` },
    { title: "Daily calorie target", detail: `${profileData.profile.daily_calorie_target} kcal` },
    { title: "Current steps", detail: `${profileData.profile.steps} steps` },
  ], (item) => makeListCard(item.title, item.detail));

  renderList(document.querySelector("#extension-scope"), extension.items, (item) =>
    makeListCard("Next phase", item)
  );
}

document.querySelector("#user-select").addEventListener("change", loadProfile);
await loadProfile();
