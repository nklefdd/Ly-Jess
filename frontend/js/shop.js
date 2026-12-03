
const CATEGORY_EN = {
  dogs: "Dogs",
  cats: "Cats",
  rodents: "Rodents & rabbits",
  birds: "Birds",
  gear: "Accessories",
  treats: "Treats & vitamins",
};

const CATEGORY_ICONS = {
  dogs: '<path d="M5 9l-1.5-4 4 2M19 9l1.5-4-4 2"/><path d="M6 9c0-2 2.5-3.5 6-3.5S18 7 18 9v4.5a6 6 0 0 1-12 0z"/><circle cx="9.5" cy="11.5" r=".6"/><circle cx="14.5" cy="11.5" r=".6"/><path d="M11 15h2l-1 1.2z"/>',
  cats: '<path d="M5 4l3 4h8l3-4v9a7 7 0 0 1-14 0z"/><circle cx="9.5" cy="12" r=".6"/><circle cx="14.5" cy="12" r=".6"/><path d="M11 15h2l-1 1z M4 15h3M17 15h3"/>',
  rodents: '<circle cx="8" cy="7" r="2.5"/><circle cx="16" cy="7" r="2.5"/><path d="M5 14a7 6 0 0 1 14 0c0 3.3-3.1 6-7 6s-7-2.7-7-6z"/><circle cx="10" cy="13" r=".6"/><circle cx="14" cy="13" r=".6"/><path d="M11.2 16h1.6"/>',
  birds: '<path d="M14 5a4 4 0 0 0-4 4v3l-6 7h7a6 6 0 0 0 6-6V9"/><path d="M17 9h3l-3-2"/><circle cx="14" cy="8" r=".6"/>',
  gear: '<circle cx="7" cy="17" r="4"/><path d="M10 14l8-8M15 4l5 5"/>',
  treats: '<path d="M6 8a2.5 2.5 0 1 1 3-3.5l6.5 6.5A2.5 2.5 0 1 1 19 16a2.5 2.5 0 1 1-3.5 3L9 12.5A2.5 2.5 0 1 1 6 8z"/>',
};

function fetchCategories() {
  return api("/categories", { auth: false });
}

function fetchProducts(params) {
  const query = new URLSearchParams(params).toString();
  return api(`/products?${query}`, { auth: false });
}

function fetchProduct(id) {
  return api(`/products/${id}`, { auth: false });
}

function categoryName(category) {
  return t(category.name, CATEGORY_EN[category.slug] || category.name);
}

function formatPrice(price) {
  return `${Number(price).toLocaleString(getLocale())} ₴`;
}

function iconSvg(slug) {
  return `<svg viewBox="0 0 24 24" aria-hidden="true" class="stroke">${CATEGORY_ICONS[slug] || ""}</svg>`;
}

function photoHtml(src, slug, alt, lazy = true) {
  try {
    const address = src && new URL(src, document.baseURI);
    if (address && (address.protocol === "https:" || address.protocol === "http:")) {
      const loading = lazy ? ' loading="lazy"' : "";
      return `<img src="${escapeHtml(src)}" alt="${escapeHtml(alt)}"${loading} data-fallback="${escapeHtml(slug)}">`;
    }
  } catch {}
  return `<span class="photo-fallback">${iconSvg(slug)}</span>`;
}

document.addEventListener(
  "error",
  (event) => {
    const img = event.target;
    if (img.tagName === "IMG" && img.dataset.fallback) {
      img.outerHTML = `<span class="photo-fallback">${iconSvg(img.dataset.fallback)}</span>`;
    }
  },
  true
);

function escapeHtml(text) {
  return String(text).replace(/[&<>"']/g, (ch) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[ch]);
}

function cardHtml(p) {
  return `<a class="shop-card" href="product.html?id=${p.id}">
    <div class="shop-card-img">${photoHtml(p.image, p.category, p.name)}</div>
    <span class="shop-card-brand">${escapeHtml(p.brand)}</span>
    <h3>${escapeHtml(p.name)}</h3>
    <span class="shop-card-size">${escapeHtml(p.size)}</span>
    <strong class="shop-card-price">${formatPrice(p.price)}</strong>
  </a>`;
}

function renderShopCards(container, products) {
  container.innerHTML = products.map(cardHtml).join("");
  [...container.children].forEach((card, i) => {
    const group = document.createElement("div");
    group.className = "purchase-card";
    card.replaceWith(group);
    group.append(card, purchase.actions(products[i]));
  });
}
