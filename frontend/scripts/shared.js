export async function fetchJson(url, options) {
  const response = await fetch(url, options);
  if (!response.ok) {
    throw new Error(`Request failed for ${url}`);
  }
  return response.json();
}

export function saveSession(token, user) {
  sessionStorage.setItem("nutrivision-token", token);
  sessionStorage.setItem("nutrivision-user", user.id);
  sessionStorage.setItem("nutrivision-user-name", user.name);
}

export function clearSession() {
  sessionStorage.removeItem("nutrivision-token");
  sessionStorage.removeItem("nutrivision-user");
  sessionStorage.removeItem("nutrivision-user-name");
}

export function ensureSession(redirectTo = "/login") {
  const token = sessionStorage.getItem("nutrivision-token");
  if (!token) {
    window.location.href = redirectTo;
    return false;
  }
  return true;
}

export function titleCase(value) {
  return String(value).replace(/_/g, " ").replace(/\b\w/g, (char) => char.toUpperCase());
}

export function initials(name) {
  return String(name)
    .split(" ")
    .slice(0, 2)
    .map((part) => part[0] ?? "")
    .join("")
    .toUpperCase();
}

export function renderUserContext(users, selectId = "user-select", avatarId = "topbar-avatar", nameId = "topbar-name", roleId = "topbar-role") {
  const select = document.querySelector(`#${selectId}`);
  const avatar = document.querySelector(`#${avatarId}`);
  const name = document.querySelector(`#${nameId}`);
  const subtitle = document.querySelector(`#${roleId}`);
  if (!select || !users.length) return users[0] ?? null;

  select.innerHTML = "";
  users.forEach((user) => {
    const option = document.createElement("option");
    option.value = user.id;
    option.textContent = user.name;
    select.appendChild(option);
  });

  const saved = sessionStorage.getItem("nutrivision-user");
  select.value = users.some((user) => user.id === saved) ? saved : users[0].id;

  const sync = () => {
    const active = users.find((user) => user.id === select.value) ?? users[0];
    sessionStorage.setItem("nutrivision-user", active.id);
    if (avatar) avatar.textContent = initials(active.name);
    if (name) name.textContent = active.name;
    if (subtitle) subtitle.textContent = active.goal;
    return active;
  };

  sync();
  select.addEventListener("change", sync);
  return users.find((user) => user.id === select.value) ?? users[0];
}

export function currentUserId(users, selectId = "user-select") {
  const select = document.querySelector(`#${selectId}`);
  if (select?.value) return select.value;
  return sessionStorage.getItem("nutrivision-user") || users[0]?.id || "";
}

export function makeListCard(title, detail, extra = "", tag = "") {
  const card = document.createElement("article");
  card.className = "list-card";
  card.innerHTML = `<div class="row"><strong>${title}</strong>${tag ? `<span class="tag">${tag}</span>` : ""}</div><div class="subtle">${detail}</div>${extra ? `<small>${extra}</small>` : ""}`;
  return card;
}

export function renderList(root, items, formatter) {
  root.innerHTML = "";
  items.forEach((item) => root.appendChild(formatter(item)));
}

export function renderMetricCards(root, items) {
  renderList(root, items, (item) => {
    const card = document.createElement("article");
    card.className = "metric-card";
    card.innerHTML = `<small>${item.label}</small><strong>${item.value} ${item.suffix ?? ""}</strong>`;
    return card;
  });
}

export function renderLineChart(svgId, pointsA, pointsB, colorA = "#19b092", colorB = "#4ea7dd") {
  const svg = document.querySelector(`#${svgId}`);
  if (!svg) return;
  const width = 420;
  const height = 130;
  const build = (points) =>
    points
      .map((point, index) => `${index === 0 ? "M" : "L"} ${index * (width / Math.max(points.length - 1, 1))} ${height - point}`)
      .join(" ");
  svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
  svg.innerHTML = `
    <path d="${build(pointsA)}" fill="none" stroke="${colorA}" stroke-width="4" stroke-linecap="round"/>
    <path d="${build(pointsB)}" fill="none" stroke="${colorB}" stroke-width="4" stroke-linecap="round"/>
  `;
}
