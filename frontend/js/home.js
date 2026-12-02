const slider = document.querySelector("[data-slider]");
const slides = [...slider.querySelectorAll("[data-slide]")];
const dots = [...slider.querySelectorAll("[data-dot]")];
const AUTOPLAY_MS = 6000;
let current = 0;
let timer;

function show(index) {
  current = (index + slides.length) % slides.length;
  slides.forEach((slide, i) => {
    slide.classList.toggle("is-active", i === current);
    slide.inert = i !== current;
  });
  dots.forEach((dot, i) => dot.classList.toggle("is-active", i === current));
}

function restartAutoplay() {
  clearInterval(timer);
  if (slider.contains(document.activeElement)) return;
  if (!window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    timer = setInterval(() => show(current + 1), AUTOPLAY_MS);
  }
}

slider.querySelector("[data-prev]").addEventListener("click", () => {
  show(current - 1);
  restartAutoplay();
});

slider.querySelector("[data-next]").addEventListener("click", () => {
  show(current + 1);
  restartAutoplay();
});

dots.forEach((dot) => {
  dot.addEventListener("click", () => {
    show(Number(dot.dataset.dot));
    restartAutoplay();
  });
});

// Фото підставляються, лише якщо файл існує. Інакше лишається фірмовий фон.
document.querySelectorAll("[data-photo]").forEach((element) => {
  const img = new Image();
  img.onload = () => {
    element.style.backgroundImage = `url("${img.src}")`;
    element.classList.add("has-photo");
  };
  img.src = element.dataset.photo;
});

slider.addEventListener("focusin", restartAutoplay);
slider.addEventListener("focusout", () => requestAnimationFrame(restartAutoplay));
restartAutoplay();

// Показуємо графік на сьогодні і чи відкритий магазин зараз.
const todayRow = document.querySelector(".hours .is-today");
const todayValue = document.querySelector("[data-today]");
const openStatus = document.querySelector("[data-open-status] span");

function renderOpenStatus() {
  if (!todayRow || !todayValue) return;
  const hours = todayRow.lastElementChild.textContent;
  const [from, to] = hours.split(" - ").map((time) => {
    const [h, m] = time.split(":").map(Number);
    return h * 60 + m;
  });
  const now = new Date();
  const minutes = now.getHours() * 60 + now.getMinutes();
  const isOpen = minutes >= from && minutes < to;
  todayValue.textContent = hours;
  openStatus.textContent = isOpen ? t("Зараз відчинено", "Open now") : t("Зараз зачинено", "Closed now");
  openStatus.parentElement.classList.toggle("is-closed", !isOpen);
}

renderOpenStatus();
document.addEventListener("langchange", renderOpenStatus);

const homeCategories = document.querySelector("[data-home-categories]");
const homeProducts = document.querySelector("[data-home-products]");
const homeCategoryStatus = document.querySelector("[data-home-category-status]");
const homeProductStatus = document.querySelector("[data-home-product-status]");

let homeCategoryData = null;
let homeProductData = null;

function renderHomeCatalog() {
  if (Array.isArray(homeCategoryData)) {
    homeCategoryStatus.textContent = homeCategoryData.length
      ? "" : t("Категорій поки немає.", "No categories yet.");
    homeCategories.innerHTML = homeCategoryData.map((category) =>
      `<a class="home-category" href="catalog.html?cat=${encodeURIComponent(category.slug)}">
        ${iconSvg(category.slug)}
        <span>${escapeHtml(categoryName(category))}</span>
      </a>`
    ).join("");
  } else {
    homeCategoryStatus.textContent = homeCategoryData === null
      ? t("Завантажуємо категорії…", "Loading categories…")
      : t("Не вдалося завантажити категорії.", "Could not load categories.");
  }

  if (Array.isArray(homeProductData)) {
    homeProductStatus.textContent = homeProductData.length
      ? "" : t("Наразі немає товарів у наявності.", "No products in stock right now.");
    renderShopCards(homeProducts, homeProductData);
  } else {
    homeProductStatus.textContent = homeProductData === null
      ? t("Завантажуємо товари…", "Loading products…")
      : t("Не вдалося завантажити товари.", "Could not load products.");
  }
}

async function loadHomeCatalog() {
  try {
    homeCategoryData = await fetchCategories();
    renderHomeCatalog();
    const responses = await Promise.allSettled(homeCategoryData.map(({ slug }) =>
      fetchProducts({ category: slug, in_stock: true, page_size: 1, ordering: "id" })
    ));
    const products = responses.flatMap((response) =>
      response.status === "fulfilled" ? response.value.results : []
    );
    homeProductData = products.length || responses.every((r) => r.status === "fulfilled")
      ? products : false;
  } catch {
    homeCategoryData = false;
    homeProductData = false;
  }
  renderHomeCatalog();
}

document.addEventListener("langchange", renderHomeCatalog);
renderHomeCatalog();
loadHomeCatalog();
