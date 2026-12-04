(() => {
  const directory = document.querySelector("[data-brand-directory]");
  const search = document.querySelector("[data-brand-search]");
  const homeList = document.querySelector("[data-home-brand-list]");
  const preview = document.querySelector("[data-home-brand-fade]");
  const status = document.querySelector("[data-brand-status], [data-home-brand-status]");
  let brands = null;

  function renderCards(list, entries) {
    const cards = entries.map(brand => {
      const url = new URLSearchParams({brand: brand.name});
      const card = document.createElement("a");
      card.className = "brand-card";
      card.href = `catalog.html?${url}`;

      const name = document.createElement("strong");
      name.textContent = brand.name;
      if (brand.image) {
        const logo = document.createElement("img");
        logo.className = "brand-card-image";
        logo.alt = "";
        logo.loading = "lazy";
        logo.decoding = "async";
        logo.addEventListener("error", () => {
          if (logo.getAttribute("src") !== brand.image_path && brand.image_path) {
            logo.src = brand.image_path;
          } else {
            logo.remove();
          }
        });
        logo.src = brand.image;
        card.append(logo);
      }
      card.append(name);
      return card;
    });
    list.replaceChildren(...cards);
  }

  function render() {
    if (search) {
      search.placeholder = t("Пошук бренду", "Search brands", "搜索品牌");
      search.setAttribute("aria-label", search.placeholder);
    }
    if (!Array.isArray(brands)) {
      status.textContent = brands === null
        ? t("Завантажуємо бренди…", "Loading brands…", "正在加载品牌…")
        : t("Не вдалося завантажити бренди.", "Could not load brands.", "无法加载品牌。");
      return;
    }
    if (directory) {
      const query = search.value.trim().toLocaleLowerCase(getLocale());
      const filtered = brands.filter(brand => brand.name.toLocaleLowerCase(getLocale()).includes(query))
        .sort((a, b) => a.name.localeCompare(b.name, getLocale()));
      status.textContent = filtered.length
        ? "" : t("Брендів не знайдено.", "No brands found.", "没有找到品牌。");
      renderCards(directory, filtered);
      return;
    }

    const featured = [...brands].sort((a, b) => b.products_count - a.products_count
      || a.name.localeCompare(b.name, getLocale()));
    status.textContent = featured.length ? "" : t("Брендів поки немає.", "No brands yet.", "暂无品牌。");
    renderCards(homeList, featured.slice(0, 10));
    renderCards(preview, featured.slice(10, 15));
    preview.hidden = featured.length <= 10;
  }

  search?.addEventListener("input", render);
  document.addEventListener("langchange", render);
  render();
  api("/brands", {auth: false}).then(response => {
    brands = response;
    render();
  }).catch(() => {
    brands = false;
    render();
  });
})();
