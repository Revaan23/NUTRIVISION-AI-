import { clearSession, fetchJson, saveSession } from "./shared.js";

clearSession();

const loginForm = document.querySelector("#login-form");
const registerForm = document.querySelector("#register-form");
const loginMessage = document.querySelector("#login-message");
const registerMessage = document.querySelector("#register-message");
const showLogin = document.querySelector("#show-login");
const showRegister = document.querySelector("#show-register");

function setMode(mode) {
  const login = mode === "login";
  loginForm.classList.toggle("view-hidden", !login);
  registerForm.classList.toggle("view-hidden", login);
  showLogin.classList.toggle("active", login);
  showRegister.classList.toggle("active", !login);
}

showLogin.addEventListener("click", () => setMode("login"));
showRegister.addEventListener("click", () => setMode("register"));

loginForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  loginMessage.textContent = "Signing in...";
  const data = await fetchJson("/api/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      email: document.querySelector("#login-email").value,
      password: document.querySelector("#login-password").value,
    }),
  });

  if (!data.success) {
    loginMessage.textContent = data.message;
    return;
  }

  saveSession(data.token, data.user);
  window.location.href = "/dashboard";
});

registerForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  registerMessage.textContent = "Creating account...";
  const data = await fetchJson("/api/auth/register", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      name: document.querySelector("#register-name").value,
      email: document.querySelector("#register-email").value,
      password: document.querySelector("#register-password").value,
      age: Number(document.querySelector("#register-age").value),
      weight: Number(document.querySelector("#register-weight").value),
      height: Number(document.querySelector("#register-height").value),
      goal_type: document.querySelector("#register-goal").value,
    }),
  });
  saveSession(data.token, data.user);
  window.location.href = "/dashboard";
});
