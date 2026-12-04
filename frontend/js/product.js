const item = document.querySelector("[data-item]");
const missing = document.querySelector("[data-missing]");
const mainPhoto = document.querySelector("[data-photo-main]");
const thumbs = document.querySelector("[data-thumbs]");
const crumbCat = document.querySelector("[data-crumb-cat]");

const productId = Number(new URLSearchParams(location.search).get("id"));
let product = null;
let current = 0;

function photos() {
  if (product.images && product.images.length) return product.images;
  return product.image ? [product.image] : [];
}

function showPhoto(index) {
  current = index;
  mainPhoto.innerHTML = photoHtml(photos()[index], product.category, product.name, false);
  thumbs.querySelectorAll("button").forEach((button, i) => {
    button.classList.toggle("is-active", i === index);
    button.setAttribute("aria-pressed", String(i === index));
  });
}

function render() {
  const catName = categoryName({ slug: product.category, name: product.category_name });
  document.title = `${product.name} - Ly-Jess`;
  crumbCat.textContent = catName;
  crumbCat.href = `catalog.html?cat=${product.category}`;

  document.querySelector("[data-brand]").textContent = product.brand;
  document.querySelector("[data-name]").textContent = product.name;
  document.querySelector("[data-size]").textContent = t(`Фасування: ${product.size}`, `Size: ${product.size}`, `规格：${product.size}`);
  document.querySelector("[data-price]").textContent = formatPrice(product.price);
  const available = product.stock > 0;
  const stockStatus = document.querySelector("[data-stock-status]");
  stockStatus.classList.toggle("is-available", available);
  stockStatus.textContent = available
    ? t(`У наявності: ${product.stock} шт.`, `In stock: ${product.stock} units`, `库存：${product.stock} 件`)
    : t("Немає в наявності", "Out of stock");
  document.querySelector("[data-sku]").textContent = t(`Артикул: ${product.sku}`, `SKU: ${product.sku}`, `货号：${product.sku}`);
  [
    ["brand", product.brand],
    ["size", product.size],
    ["category", catName],
  ].forEach(([key, value]) => {
    document.querySelector(`[data-product-${key}]`).textContent = value;
    const row = document.querySelector(`[data-product-${key}-row]`);
    if (row) row.hidden = !value;
  });
  document.querySelector("[data-desc]").textContent = product.description
    || t("Опис цього товару ще доповнюється.", "A description will be added soon.");

  const list = photos();
  thumbs.hidden = list.length < 2;
  thumbs.innerHTML = list
    .map(
      (src, i) => `<button type="button" data-index="${i}" aria-label="${t("Фото", "Photo")} ${i + 1}">
        ${photoHtml(src, product.category, "", false)}</button>`
    )
    .join("");
  showPhoto(Math.min(current, Math.max(list.length - 1, 0)));
  document.querySelector("[data-product-purchase]").replaceChildren(purchase.actions(product, true));
  item.hidden = false;
}

const SHELF_LIMIT = 6;
const relatedShelf = document.querySelector("[data-product-related]");
const recommendationsShelf = document.querySelector("[data-product-recommendations]");
const recentShelf = document.querySelector("[data-product-recent]");
const alertSection = document.querySelector("[data-stock-alert]");
const alertButton = alertSection.querySelector("[data-stock-toggle]");
const alertFeedback = alertSection.querySelector("[data-stock-feedback]");
const recentKey = "lyjess-recent-products";
const alertPath = "/products/" + productId + "/stock-alert";
let relatedProducts = [];
let recommendedProducts = [];
let recentProducts = [];
let alertState = null;
let alertBusy = false;
let alertFailed = false;

function renderStockAlert() {
  alertSection.hidden = product.stock > 0;
  if (alertSection.hidden) return;
  alertSection.querySelector("[data-stock-login]").hidden = Boolean(tokens.access);
  alertSection.querySelector("[data-stock-link]").hidden = alertState?.linked !== false;
  alertButton.hidden = !alertState?.linked && !alertState?.subscribed && !alertFailed;
  alertButton.disabled = alertBusy;
  alertButton.textContent = alertFailed && !alertState
    ? t("Повторити спробу", "Try again", "重试")
    : alertState?.subscribed
      ? t("Скасувати сповіщення", "Cancel alert", "取消提醒")
      : t("Сповістити, коли з’явиться", "Notify me when available", "有货时通知我");
  alertButton.setAttribute("aria-pressed", String(Boolean(alertState?.subscribed)));
  alertFeedback.textContent = alertFailed
    ? t("Не вдалося оновити сповіщення.", "Could not update the alert.", "无法更新提醒。")
    : alertState?.subscribed
      ? t("Напишемо в Discord, коли товар з’явиться.", "We’ll message you on Discord when it returns.", "补货后我们会在 Discord 通知你。")
      : "";
}

async function updateStockAlert(method) {
  alertBusy = true;
  alertFailed = false;
  renderStockAlert();
  try {
    const result = await api(alertPath, {method});
    alertState = method === "GET"
      ? result
      : {...alertState, subscribed: method === "POST"};
  } catch (error) {
    if (error.status === 409) {
      try { alertState = await api(alertPath); } catch {}
    }
    alertFailed = true;
  } finally {
    alertBusy = false;
    renderStockAlert();
  }
}

alertButton.addEventListener("click", () => {
  updateStockAlert(!alertState ? "GET" : alertState.subscribed ? "DELETE" : "POST");
});

async function loadRecentProducts() {
  let ids = [];
  try {
    const previous = JSON.parse(localStorage.getItem(recentKey) || "[]");
    if (Array.isArray(previous)) {
      ids = [...new Set(previous)].filter(id => Number.isSafeInteger(id) && id > 0
        && id !== product.id).slice(0, SHELF_LIMIT);
    }
  } catch {}
  try { localStorage.setItem(recentKey, JSON.stringify([product.id, ...ids])); } catch {}

  const results = await Promise.allSettled(ids.map(fetchProduct));
  recentProducts = results.filter(result => result.status === "fulfilled").map(result => result.value);
  renderShelves();
}

function selectShelf(candidates, excluded) {
  const names = new Set(excluded.map(item => item.name.trim().toLowerCase()));
  const chosen = [];
  for (const candidate of candidates) {
    const name = candidate.name.trim().toLowerCase();
    if (names.has(name)) continue;
    names.add(name);
    chosen.push(candidate);
    if (chosen.length === SHELF_LIMIT) break;
  }
  return chosen;
}

function renderShelves() {
  [
    [relatedShelf, relatedProducts],
    [recommendationsShelf, recommendedProducts],
    [recentShelf, recentProducts],
  ].forEach(([section, entries]) => {
    section.hidden = !entries.length;
    if (entries.length) renderShopCards(section.querySelector(".product-shelf-grid"), entries);
  });
}

async function loadShelves() {
  const query = {in_stock: true, page_size: 36};
  const categories = ["gear", "treats"].filter(category => category !== product.category);
  const extras = categories.map(category => fetchProducts({
    ...query, category, ...(product.animal !== "other" ? {animal: product.animal} : {}),
  }));
  const [similar, ...accessories] = await Promise.allSettled([
    fetchProducts({...query, category: product.category}),
    ...extras,
  ]);
  const rows = result => result.status === "fulfilled" ? result.value.results : [];
  const nearby = rows(similar);
  const extraRows = accessories.map(rows);
  const preferred = extraRows.flatMap(items => items.slice(0, 3));
  const remaining = extraRows.flatMap(items => items.slice(3));

  relatedProducts = selectShelf(nearby, [product]);
  recommendedProducts = selectShelf([...preferred, ...remaining, ...nearby], [product, ...relatedProducts]);
  renderShelves();
}

thumbs.addEventListener("click", (event) => {
  const button = event.target.closest("[data-index]");
  if (button) showPhoto(Number(button.dataset.index));
});

document.addEventListener("langchange", () => {
  if (product) {
    render();
    renderShelves();
    renderStockAlert();
  }
});

function showMissing() {
  missing.hidden = false;
  crumbCat.hidden = true;
}

if (Number.isInteger(productId) && productId > 0) {
  fetchProduct(productId)
    .then((data) => {
      product = data;
      render();
      renderStockAlert();
      if (product.stock === 0 && tokens.access) updateStockAlert("GET");
      loadShelves();
      loadRecentProducts();
    })
    .catch(showMissing);
} else {
  showMissing();
}
