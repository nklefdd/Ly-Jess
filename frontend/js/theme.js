const THEME_KEY = "lyjess-theme";

function readTheme() {
  try {
    return localStorage.getItem(THEME_KEY) === "dark" ? "dark" : "light";
  } catch {
    return "light";
  }
}

document.documentElement.dataset.theme = readTheme();

document.addEventListener("DOMContentLoaded", () => {
  const toggle = document.querySelector("[data-theme-toggle]");
  if (!toggle) return;

  function renderThemeToggle() {
    const dark = document.documentElement.dataset.theme === "dark";
    const label = t("Темна тема", "Dark theme");
    toggle.setAttribute("aria-pressed", String(dark));
    toggle.setAttribute("aria-label", label);
    toggle.title = dark ? t("Світла тема", "Light theme") : label;
  }

  toggle.addEventListener("click", () => {
    const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    try {
      localStorage.setItem(THEME_KEY, next);
    } catch {}
    renderThemeToggle();
  });
  document.addEventListener("langchange", renderThemeToggle);
  renderThemeToggle();
});
