const header = document.querySelector("[data-header]");
const LANG_KEY = "lyjess-lang";

// ---------- Хедер ----------

// На головній хедер прозорий над банером і стає білим після прокрутки.
function updateHeader() {
  header.classList.toggle("is-scrolled", window.scrollY > 40);
}

if (!header.classList.contains("is-solid")) {
  updateHeader();
  window.addEventListener("scroll", updateHeader, { passive: true });
}

// ---------- Бокові панелі: меню, обране, кошик ----------

let openPanel = null;

function setPanel(name) {
  if (openPanel) {
    openPanel.classList.remove("is-open");
    openPanel.setAttribute("aria-hidden", "true");
  }
  document.querySelectorAll("[data-panel-open]").forEach((button) => {
    button.setAttribute("aria-expanded", String(button.dataset.panelOpen === name));
  });

  openPanel = name ? document.querySelector(`[data-panel="${name}"]`) : null;
  document.body.classList.toggle("drawer-open", Boolean(openPanel));
  if (!openPanel) return;
  openPanel.classList.add("is-open");
  openPanel.setAttribute("aria-hidden", "false");
  openPanel.querySelector("a, button").focus();
}

document.querySelectorAll("[data-panel-open]").forEach((button) => {
  button.addEventListener("click", () => setPanel(button.dataset.panelOpen));
});

document.querySelectorAll("[data-drawer-close]").forEach((element) => {
  element.addEventListener("click", () => setPanel(null));
});

document.querySelectorAll(".drawer-nav a").forEach((link) => {
  link.addEventListener("click", () => setPanel(null));
});

// Гість бачить у панелях пропозицію увійти, користувач - порожній стан.
document.querySelectorAll("[data-guest]").forEach((el) => {
  el.hidden = Boolean(tokens.access);
});
document.querySelectorAll("[data-user]").forEach((el) => {
  el.hidden = !tokens.access;
});

if (tokens.access) {
  const account = document.querySelector("[data-account]");
  account.href = "profile.html";
  account.title = "Профіль";
  document.querySelectorAll("[data-account-link]").forEach((link) => {
    link.href = "profile.html";
  });
}

// ---------- Мова ----------

function getLang() {
  try {
    return localStorage.getItem(LANG_KEY) || "uk";
  } catch {
    return "uk";
  }
}

// Повертає текст поточною мовою: t("Привіт", "Hello").
function t(uk, en) {
  return getLang() === "en" ? en : uk;
}

function applyLang(lang) {
  document.documentElement.lang = lang;
  document.querySelectorAll("[data-i18n]").forEach((element) => {
    if (element.dataset.uk === undefined) element.dataset.uk = element.textContent;
    const key = element.dataset.i18n;
    element.textContent = lang === "en" && EN[key] ? EN[key] : element.dataset.uk;
  });
  document.querySelectorAll("[data-lang-code]").forEach((code) => {
    code.textContent = lang === "en" ? "EN" : "UK";
  });
  document.querySelectorAll("[data-lang-option]").forEach((option) => {
    option.classList.toggle("is-selected", option.dataset.langOption === lang);
    option.setAttribute("aria-selected", String(option.dataset.langOption === lang));
  });
  document.querySelectorAll("[data-lang-search]").forEach((input) => {
    input.placeholder = t("Пошук мови", "Search language");
  });
  if (tokens.access) {
    document.querySelectorAll('[data-i18n="drawer_login"]').forEach((label) => {
      label.textContent = t("Мій профіль", "My profile");
    });
  }
  document.dispatchEvent(new CustomEvent("langchange", { detail: lang }));
}

function closeLangMenus(except) {
  document.querySelectorAll("[data-lang].is-open").forEach((menu) => {
    if (menu === except) return;
    menu.classList.remove("is-open");
    menu.querySelector("[data-lang-toggle]").setAttribute("aria-expanded", "false");
  });
}

document.querySelectorAll("[data-lang]").forEach((menu) => {
  const toggle = menu.querySelector("[data-lang-toggle]");
  const search = menu.querySelector("[data-lang-search]");
  const options = [...menu.querySelectorAll("[data-lang-option]")];
  const aliases = { uk: "українська ukrainian укр ukr uk", en: "english англійська eng en" };

  toggle.addEventListener("click", (event) => {
    event.stopPropagation();
    const open = !menu.classList.contains("is-open");
    closeLangMenus(menu);
    menu.classList.toggle("is-open", open);
    toggle.setAttribute("aria-expanded", String(open));
    if (open) search.focus();
  });

  menu.addEventListener("click", (event) => event.stopPropagation());

  search.addEventListener("input", () => {
    const query = search.value.trim().toLowerCase();
    options.forEach((option) => {
      option.hidden = query !== "" && !aliases[option.dataset.langOption].includes(query);
    });
  });

  options.forEach((option) => {
    option.addEventListener("click", () => {
      const lang = option.dataset.langOption;
      try {
        localStorage.setItem(LANG_KEY, lang);
      } catch {
        // Без localStorage мова просто не запам'ятається між сторінками.
      }
      applyLang(lang);
      closeLangMenus();
    });
  });
});

document.addEventListener("click", () => closeLangMenus());

document.addEventListener("keydown", (event) => {
  if (event.key !== "Escape") return;
  closeLangMenus();
  setPanel(null);
});

// ---------- Карта у футері ----------

// Карта Google вантажиться лише після натискання, щоб сторінка відкривалася швидше.
const mapBox = document.querySelector("[data-map]");
if (mapBox) {
  mapBox.querySelector("[data-map-show]").addEventListener("click", () => {
    const frame = document.createElement("iframe");
    frame.src = mapBox.dataset.src;
    frame.title = "Ly-Jess на карті";
    frame.loading = "lazy";
    frame.referrerPolicy = "no-referrer-when-downgrade";
    mapBox.replaceChildren(frame);
  });
}

// ---------- Графік роботи ----------

// Підсвічуємо сьогоднішній день.
const todayIndex = (new Date().getDay() + 6) % 7;
document.querySelectorAll(`[data-day="${todayIndex}"]`).forEach((row) => row.classList.add("is-today"));

applyLang(getLang());
