const grid = document.querySelector("[data-grid]");
const chips = document.querySelector("[data-chips]");
const brandFilter = document.querySelector("[data-brand-filter]");
const clearBrand = brandFilter.querySelector("[data-clear-brand]");
const search = document.querySelector("[data-search]");
const sort = document.querySelector("[data-sort]");
const filterForm = document.querySelector("[data-catalog-filters]");
const filterError = filterForm.querySelector("[data-filter-error]");
const minimum = filterForm.elements.min_price;
const maximum = filterForm.elements.max_price;
const inStock = filterForm.elements.in_stock;
const catalogStatus = document.querySelector("[data-catalog-status]");
const empty = document.querySelector("[data-empty]");
const moreButton = document.querySelector("[data-more]");

const PAGE_SIZE = 24;
const params = new URLSearchParams(location.search);

let categories = [];
let activeCategory = params.get("cat") || "all";
let activeBrand = (params.get("brand") || "").trim();
let page = 1;
let total = 0;
let products = [];
let requestId = 0;
let searchTimer;
search.value = params.get("q") || "";
const sortParam = params.get("ordering");
sort.value = ["price", "-price", "-id"].includes(sortParam) ? sortParam : "";
minimum.value = params.get("min_price") || "";
maximum.value = params.get("max_price") || "";
inStock.checked = params.get("in_stock") === "true";
if (!validPriceRange()) minimum.value = maximum.value = "";
let appliedFilters = stockAndPriceFilters();

function validPriceRange() {
  return minimum.validity.valid && maximum.validity.valid
    && (!minimum.value || !maximum.value || minimum.valueAsNumber <= maximum.valueAsNumber);
}

function stockAndPriceFilters() {
  return Object.fromEntries([
    ["in_stock", inStock.checked ? "true" : ""],
    ["min_price", minimum.value],
    ["max_price", maximum.value],
  ].filter(([, value]) => value !== ""));
}

function renderChips() {
  const items = [{slug: "all", label: t("Усі", "All", "全部")}].concat(
    categories.map(category => ({slug: category.slug, label: categoryName(category)}))
  );
  chips.innerHTML = items
    .map(
      (item) => `<button type="button" class="chip${item.slug === activeCategory ? " is-active" : ""}"
        data-cat="${item.slug}" aria-pressed="${item.slug === activeCategory}">
        ${escapeHtml(item.label)}</button>`
    )
    .join("");
}

function renderGrid() {
  renderShopCards(grid, products);
  empty.hidden = products.length > 0;
  moreButton.hidden = products.length >= total;
  catalogStatus.textContent = "";
}

function showError() {
  grid.innerHTML = "";
  moreButton.hidden = true;
  empty.hidden = true;
  catalogStatus.textContent = t(
    "Не вдалося завантажити товари. Перевірте, що бекенд запущено.",
    "Could not load products. Make sure the backend is running."
  );
}

async function loadProducts({ append = false } = {}) {
  const id = ++requestId;
  const query = { page, page_size: PAGE_SIZE, ...appliedFilters };
  if (activeCategory !== "all") query.category = activeCategory;
  if (activeBrand) query.brand = activeBrand;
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
  const next = new URLSearchParams(appliedFilters);
  if (activeCategory !== "all") next.set("cat", activeCategory);
  if (activeBrand) next.set("brand", activeBrand);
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

clearBrand.addEventListener("click", () => {
  activeBrand = "";
  localizeControls();
  renderChips();
  reload();
  search.focus();
});

sort.addEventListener("change", reload);
filterForm.addEventListener("submit", event => {
  event.preventDefault();
  filterError.hidden = validPriceRange();
  if (!filterError.hidden) return;
  appliedFilters = stockAndPriceFilters();
  reload();
});
filterForm.addEventListener("input", () => { filterError.hidden = true; });
filterForm.addEventListener("reset", () => {
  filterError.hidden = true;
  appliedFilters = {};
  reload();
});

search.addEventListener("input", () => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(reload, 300);
});

moreButton.addEventListener("click", () => {
  page += 1;
  loadProducts({ append: true });
});

function localizeControls() {
  brandFilter.hidden = !activeBrand;
  clearBrand.querySelector("[data-brand-value]").textContent = activeBrand;
  clearBrand.setAttribute("aria-label", t(`Прибрати фільтр за брендом ${activeBrand}`,
    `Clear brand filter for ${activeBrand}`, `清除品牌筛选：${activeBrand}`));
  search.placeholder = t("Пошук товарів", "Search products");
  search.setAttribute("aria-label", search.placeholder);
  sort.setAttribute("aria-label", t("Сортувати товари", "Sort products", "商品排序"));
  filterError.textContent = t("Ціна від має бути меншою або рівною ціні до.",
    "The minimum price must be less than or equal to the maximum price.", "最低价格不能高于最高价格。");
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
