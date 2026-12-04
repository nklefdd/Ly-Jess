const homeCategories = document.querySelector("[data-home-categories]");
const homeProducts = document.querySelector("[data-home-products]");
const homeFilters = document.querySelector("[data-home-filters]");
const homeCategoryStatus = document.querySelector("[data-home-category-status]");
const homeProductStatus = document.querySelector("[data-home-product-status]");
const homeCatalogLink = document.querySelector("[data-home-catalog-link]");
const homeProductsCache = new Map();
const homeCategoryOrder = new Map(["dogs", "cats", "birds", "rodents", "gear", "treats"].map((slug, i) => [slug, i]));
let homeCategoryData = null;
let homeActiveCategory = "all";
let homeProductData = null;

function renderHomeCategories() {
  if (!Array.isArray(homeCategoryData)) {
    homeCategoryStatus.textContent = homeCategoryData === null
      ? t("Завантажуємо категорії…", "Loading categories…", "正在加载分类…")
      : t("Не вдалося завантажити категорії.", "Could not load categories.", "无法加载分类。");
    return;
  }

  homeCategoryStatus.textContent = homeCategoryData.length
    ? "" : t("Категорій поки немає.", "No categories yet.", "暂无分类。");
  homeCategories.innerHTML = homeCategoryData.map(category => {
    const slug = encodeURIComponent(category.slug);
    const art = homeCategoryOrder.has(category.slug)
      ? `<img src="img/home-category-${slug}.webp" alt="" width="440" height="440" loading="lazy" decoding="async">`
      : iconSvg(category.slug);
    return `<a class="home-category" href="catalog.html?cat=${slug}">
      <span class="home-category-art">${art}</span>
      <span class="home-category-info">
        <strong>${escapeHtml(categoryName(category))}</strong>
        <span class="home-category-arrow" aria-hidden="true">↗</span>
      </span>
    </a>`;
  }).join("");

  const filters = [
    {slug: "all", name: t("Усі", "All", "全部")},
    ...homeCategoryData.map(category => ({slug: category.slug, name: categoryName(category)})),
  ];
  homeFilters.innerHTML = filters.map(({slug, name}) =>
    `<button class="chip" type="button" data-home-category="${escapeHtml(slug)}"
      aria-pressed="${slug === homeActiveCategory}">${escapeHtml(name)}</button>`
  ).join("");
}

function renderHomeProducts() {
  if (!Array.isArray(homeProductData)) {
    const loading = homeProductData === null;
    homeProducts.replaceChildren();
    homeProducts.setAttribute("aria-busy", String(loading));
    homeProductStatus.textContent = loading
      ? t("Завантажуємо товари…", "Loading products…", "正在加载商品…")
      : t("Не вдалося завантажити товари.", "Could not load products.", "无法加载商品。");
    return;
  }

  homeProducts.setAttribute("aria-busy", "false");
  homeProductStatus.textContent = homeProductData.length
    ? "" : t("Товарів поки немає.", "No products yet.", "暂无商品。");
  renderShopCards(homeProducts, homeProductData);
  if (homeProductData.length < 2) return;

  const card = homeProducts.lastElementChild;
  const preview = document.createElement("div");
  preview.className = "home-product-preview";
  card.replaceWith(preview);
  card.inert = true;
  const label = t("Переглянути нові товари в каталозі", "See recently added products in the catalog", "在商品目录中查看新品");
  homeCatalogLink.setAttribute("aria-label", label);
  homeCatalogLink.title = label;
  homeCatalogLink.hidden = false;
  preview.append(card, homeCatalogLink);
}

async function selectHomeCategory(slug) {
  homeActiveCategory = slug;
  homeFilters.querySelectorAll("[data-home-category]").forEach(button =>
    button.setAttribute("aria-pressed", String(button.dataset.homeCategory === slug))
  );
  const query = {ordering: "-id"};
  if (slug !== "all") query.cat = slug;
  homeCatalogLink.href = `catalog.html?${new URLSearchParams(query)}`;
  if (!homeProductsCache.has(slug)) {
    const filters = {ordering: query.ordering, page_size: 6};
    if (query.cat) filters.category = query.cat;
    const request = fetchProducts(filters).then(response => response.results);
    homeProductsCache.set(slug, request);
  }

  homeProductData = null;
  renderHomeProducts();
  let products;
  try {
    products = await homeProductsCache.get(slug);
  } catch {
    homeProductsCache.delete(slug);
    products = false;
  }
  if (homeActiveCategory !== slug) return;
  homeProductData = products;
  renderHomeProducts();
}

homeFilters.addEventListener("click", (event) => {
  const button = event.target.closest("[data-home-category]");
  if (!button || (button.dataset.homeCategory === homeActiveCategory && homeProductData !== false)) return;
  selectHomeCategory(button.dataset.homeCategory);
});

async function loadHomeCatalog() {
  try {
    homeCategoryData = await fetchCategories();
    const rank = slug => homeCategoryOrder.get(slug) ?? homeCategoryOrder.size;
    homeCategoryData.sort((a, b) => rank(a.slug) - rank(b.slug));
  } catch {
    homeCategoryData = false;
  }
  renderHomeCategories();
  if (homeCategoryData === false) {
    homeProductData = false;
    renderHomeProducts();
    return;
  }
  selectHomeCategory("all");
}

document.addEventListener("langchange", () => {
  renderHomeCategories();
  renderHomeProducts();
});
renderHomeCategories();
renderHomeProducts();
loadHomeCatalog();
