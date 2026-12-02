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
  document.querySelector("[data-size]").textContent = t(`Фасування: ${product.size}`, `Size: ${product.size}`);
  document.querySelector("[data-price]").textContent = formatPrice(product.price);
  document.querySelector("[data-desc]").textContent = product.description;

  const list = photos();
  thumbs.hidden = list.length < 2;
  thumbs.innerHTML = list
    .map(
      (src, i) => `<button type="button" data-index="${i}" aria-label="${t("Фото", "Photo")} ${i + 1}">
        ${photoHtml(src, product.category, "", false)}</button>`
    )
    .join("");
  showPhoto(Math.min(current, Math.max(list.length - 1, 0)));
  document.querySelector("[data-product-purchase]").replaceChildren(purchase.actions(product));
  item.hidden = false;
}

thumbs.addEventListener("click", (event) => {
  const button = event.target.closest("[data-index]");
  if (button) showPhoto(Number(button.dataset.index));
});

document.addEventListener("langchange", () => {
  if (product) render();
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
    })
    .catch(showMissing);
} else {
  showMissing();
}
