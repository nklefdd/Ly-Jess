const profileForm = document.getElementById("profile-form");
const passwordForm = document.getElementById("password-form");
const savedMessage = document.getElementById("saved");
const passwordSaved = document.getElementById("password-saved");
const tabs = [...document.querySelectorAll("[data-tab]")];
const panels = [...document.querySelectorAll("[data-panel-tab]")];
const TAB_NAMES = tabs.map((tab) => tab.dataset.tab);

let currentUser = null;

if (!tokens.access) window.location.replace("login.html");

// ---------- Вкладки ----------

function showTab(name, { updateHash = true } = {}) {
  if (!TAB_NAMES.includes(name)) name = "orders";
  tabs.forEach((tab) => {
    const active = tab.dataset.tab === name;
    tab.classList.toggle("is-active", active);
    tab.setAttribute("aria-selected", String(active));
    // На телефоні вкладки гортаються вбік: підкручуємо до активної.
    if (active) tab.scrollIntoView({ block: "nearest", inline: "nearest" });
  });
  panels.forEach((panel) => {
    panel.hidden = panel.dataset.panelTab !== name;
  });
  if (updateHash) history.replaceState(null, "", `#${name}`);
}

tabs.forEach((tab) => {
  tab.addEventListener("click", () => showTab(tab.dataset.tab));
});

window.addEventListener("hashchange", () => showTab(location.hash.slice(1), { updateHash: false }));
showTab(location.hash.slice(1), { updateHash: false });

// ---------- Дані користувача ----------

function renderUser() {
  if (!currentUser) return;
  const fullName = [currentUser.first_name, currentUser.last_name].filter(Boolean).join(" ");
  const shownName = fullName || currentUser.phone;
  document.querySelector("[data-user-name]").textContent = shownName;
  document.querySelector("[data-user-email]").textContent = currentUser.phone || "";
  document.querySelector("[data-avatar]").textContent = shownName.trim().charAt(0).toUpperCase() || "?";
  document.querySelector("[data-user-role]").textContent =
    currentUser.role === "admin" ? t("Адміністратор", "Administrator") : t("Покупець", "Customer");
}

function fillProfile(user) {
  currentUser = user;
  renderUser();
  ["first_name", "last_name", "phone"].forEach((field) => {
    profileForm.elements[field].value = user[field] || "";
  });
}

async function loadProfile() {
  try {
    fillProfile(await api("/auth/me"));
  } catch {
    tokens.clear();
    window.location.href = "login.html";
  }
}

profileForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  savedMessage.textContent = "";
  try {
    fillProfile(await api("/auth/me", { method: "PATCH", body: formData(profileForm) }));
    showErrors(profileForm, { message: "", details: {} });
    savedMessage.textContent = t("Зміни збережено.", "Changes saved.");
  } catch (error) {
    showErrors(profileForm, error);
  }
});

// ---------- Зміна пароля ----------

passwordForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  passwordSaved.textContent = "";
  try {
    await api("/auth/change-password", { method: "POST", body: formData(passwordForm) });
    showErrors(passwordForm, { message: "", details: {} });
    passwordForm.reset();
    passwordSaved.textContent = t("Пароль змінено.", "Password changed.");
  } catch (error) {
    showErrors(passwordForm, error);
  }
});

// ---------- Вихід ----------

document.getElementById("logout").addEventListener("click", async () => {
  try {
    await api("/auth/logout", { method: "POST", body: { refresh: tokens.refresh } });
  } finally {
    tokens.clear();
    window.location.href = "login.html";
  }
});

document.addEventListener("langchange", renderUser);

loadProfile();
