const header = document.querySelector("[data-header]");
const LANG_KEY = "lyjess-lang";


function updateHeader() {
  header.classList.toggle("is-scrolled", window.scrollY > 40);
}

if (!header.classList.contains("is-solid")) {
  updateHeader();
  window.addEventListener("scroll", updateHeader, { passive: true });
}


let openPanel = null;
let panelTrigger = null;

function setPanel(name) {
  if (name && !openPanel) panelTrigger = document.activeElement;
  if (openPanel) {
    openPanel.classList.remove("is-open");
    openPanel.setAttribute("aria-hidden", "true");
  }
  document.querySelectorAll("[data-panel-open]").forEach((button) => {
    button.setAttribute("aria-expanded", String(button.dataset.panelOpen === name));
  });

  openPanel = name ? document.querySelector(`[data-panel="${name}"]`) : null;
  document.body.classList.toggle("drawer-open", Boolean(openPanel));
  if (!openPanel) {
    panelTrigger?.focus({ preventScroll: true });
    panelTrigger = null;
    return;
  }
  openPanel.classList.add("is-open");
  openPanel.setAttribute("aria-hidden", "false");
  openPanel.querySelector("a, button")?.focus({ preventScroll: true });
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


function getLang() {
  try {
    const lang = localStorage.getItem(LANG_KEY);
    return ["uk", "en", "zh-CN"].includes(lang) ? lang : "uk";
  } catch {
    return "uk";
  }
}

const zhLabels = Object.fromEntries(Object.entries(EN).map(([key, text]) => [text, ZH[key]]));

function t(uk, en, zh) {
  const lang = getLang();
  if (lang === "zh-CN") return zh ?? ZH_TEXT[en] ?? zhLabels[en] ?? en;
  return lang === "en" ? en : uk;
}

function getLocale() {
  return {"uk": "uk-UA", "en": "en-GB", "zh-CN": "zh-CN"}[getLang()];
}

function applyLang(lang) {
  document.documentElement.lang = lang;
  document.querySelectorAll("[data-i18n]").forEach((element) => {
    if (element.dataset.uk === undefined) element.dataset.uk = element.textContent;
    const key = element.dataset.i18n;
    element.textContent = lang === "zh-CN" ? ZH[key] ?? EN[key] ?? element.dataset.uk
      : lang === "en" ? EN[key] ?? element.dataset.uk : element.dataset.uk;
  });
  document.querySelectorAll("[data-lang-code]").forEach((code) => {
    code.textContent = {"uk": "UK", "en": "EN", "zh-CN": "中文"}[lang];
  });
  document.querySelectorAll("[data-lang-option]").forEach((option) => {
    option.classList.toggle("is-selected", option.dataset.langOption === lang);
    option.setAttribute("aria-selected", String(option.dataset.langOption === lang));
  });
  document.querySelectorAll("[data-lang-search]").forEach((input) => {
    input.placeholder = t("Пошук мови", "Search language");
    input.setAttribute("aria-label", input.placeholder);
  });
  if (tokens.access) {
    document.querySelectorAll('[data-i18n="drawer_login"]').forEach((label) => {
      label.textContent = t("Мій профіль", "My profile");
    });
  }
  const label = t("Мова", "Language");
  document.querySelectorAll("[data-lang-toggle]").forEach(button => button.setAttribute("aria-label", label));
  const headerLabels = {
    "[data-panel-open=menu]": t("Меню", "Menu"),
    "[data-panel-open=favorites]": t("Обране", "Favorites"),
    "[data-panel-open=cart]": t("Кошик", "Cart"),
    "[data-drawer-close]:is(button)": t("Закрити", "Close"),
  };
  Object.entries(headerLabels).forEach(([selector, name]) => {
    document.querySelectorAll(selector).forEach(button => button.setAttribute("aria-label", name));
  });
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
  const aliases = { uk: "українська ukrainian укр ukr uk", en: "english англійська eng en", "zh-CN": "简体中文 中文 chinese mandarin китайська zh cn" };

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


const todayIndex = (new Date().getDay() + 6) % 7;
document.querySelectorAll(`[data-day="${todayIndex}"]`).forEach((row) => row.classList.add("is-today"));

applyLang(getLang());
