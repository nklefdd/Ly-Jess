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

let relatedProducts = [];

function renderRelated() {
  const section = document.querySelector("[data-product-related]");
  section.hidden = !relatedProducts.length;
  if (relatedProducts.length) renderShopCards(section.querySelector("[data-related-grid]"), relatedProducts);
}

async function loadRelated() {
  try {
    const response = await fetchProducts({ category: product.category, in_stock: true, page_size: 5 });
    relatedProducts = response.results.filter(candidate => candidate.id !== product.id).slice(0, 4);
    renderRelated();
  } catch {
    relatedProducts = [];
  }
}

thumbs.addEventListener("click", (event) => {
  const button = event.target.closest("[data-index]");
  if (button) showPhoto(Number(button.dataset.index));
});

document.addEventListener("langchange", () => {
  if (product) {
    render();
    renderRelated();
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
      loadRelated();
    })
    .catch(showMissing);
} else {
  showMissing();
}
