const grid = document.querySelector("[data-grid]");
const chips = document.querySelector("[data-chips]");
const search = document.querySelector("[data-search]");
const sort = document.querySelector("[data-sort]");
const countLabel = document.querySelector("[data-count]");
const empty = document.querySelector("[data-empty]");
const moreButton = document.querySelector("[data-more]");

const PAGE_SIZE = 24;
const params = new URLSearchParams(location.search);

let categories = [];
let activeCategory = params.get("cat") || "all";
let page = 1;
let total = 0;
let products = [];
let requestId = 0;
let searchTimer;
search.value = params.get("q") || "";
const sortParam = params.get("ordering");
sort.value = ["price", "-price"].includes(sortParam) ? sortParam : "";

function renderChips() {
  const all = categories.reduce((sum, c) => sum + c.products_count, 0);
  const items = [{ slug: "all", label: t("Усі", "All"), count: all }].concat(
    categories.map((c) => ({ slug: c.slug, label: categoryName(c), count: c.products_count }))
  );
  chips.innerHTML = items
    .map(
      (item) => `<button type="button" class="chip${item.slug === activeCategory ? " is-active" : ""}"
        data-cat="${item.slug}" aria-pressed="${item.slug === activeCategory}">
        ${escapeHtml(item.label)} <span>${item.count}</span></button>`
    )
    .join("");
}

function renderCount() {
  countLabel.textContent = t(`Знайдено товарів: ${total}`, `Products found: ${total}`, `找到 ${total} 件商品`);
}

function renderGrid() {
  renderShopCards(grid, products);
  empty.hidden = products.length > 0;
  moreButton.hidden = products.length >= total;
  renderCount();
}

function showError() {
  grid.innerHTML = "";
  moreButton.hidden = true;
  empty.hidden = true;
  countLabel.textContent = t(
    "Не вдалося завантажити товари. Перевірте, що бекенд запущено.",
    "Could not load products. Make sure the backend is running."
  );
}

async function loadProducts({ append = false } = {}) {
  const id = ++requestId;
  const query = { page, page_size: PAGE_SIZE };
  if (activeCategory !== "all") query.category = activeCategory;
  if (search.value.trim()) query.search = search.value.trim();
  if (sort.value) query.ordering = sort.value;

  moreButton.disabled = true;
  try {
    const data = await fetchProducts(query);
    if (id !== requestId) return;
    total = data.count;
    products = append ? products.concat(data.results) : data.results;
    renderGrid();
  } catch {
    if (id === requestId) showError();
  } finally {
    if (id === requestId) moreButton.disabled = false;
  }
}

function updateUrl() {
  const next = new URLSearchParams();
  if (activeCategory !== "all") next.set("cat", activeCategory);
  if (search.value.trim()) next.set("q", search.value.trim());
  if (sort.value) next.set("ordering", sort.value);
  const query = next.toString();
  history.replaceState(null, "", query ? `?${query}` : location.pathname);
}

function reload() {
  clearTimeout(searchTimer);
  page = 1;
  updateUrl();
  loadProducts();
}

chips.addEventListener("click", (event) => {
  const chip = event.target.closest("[data-cat]");
  if (!chip || chip.dataset.cat === activeCategory) return;
  activeCategory = chip.dataset.cat;
  renderChips();
  reload();
});

sort.addEventListener("change", reload);

search.addEventListener("input", () => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(reload, 300);
});

moreButton.addEventListener("click", () => {
  page += 1;
  loadProducts({ append: true });
});

function localizeControls() {
  search.placeholder = t("Пошук товарів", "Search products");
  search.setAttribute("aria-label", search.placeholder);
  sort.setAttribute("aria-label", t("Сортувати за ціною", "Sort by price", "按价格排序"));
}

document.addEventListener("langchange", () => {
  localizeControls();
  if (categories.length) renderChips();
  if (total || products.length) renderGrid();
});

async function init() {
  localizeControls();
  try {
    categories = await fetchCategories();
  } catch {
    showError();
    return;
  }
  if (activeCategory !== "all" && !categories.some((c) => c.slug === activeCategory)) {
    activeCategory = "all";
  }
  renderChips();
  loadProducts();
}

init();
