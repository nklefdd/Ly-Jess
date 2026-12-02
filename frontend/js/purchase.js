const purchase = (() => {
  const cartPanel = document.querySelector('[data-panel="cart"]');
  const favoritesPanel = document.querySelector('[data-panel="favorites"]');
  const orderPanel = document.querySelector('[data-panel-tab="orders"]');
  const profileFavorites = document.querySelector('[data-panel-tab="favorites"]');
  const checkoutForm = document.querySelector("[data-checkout-form]");
  const money = value => new Intl.NumberFormat(getLang() === "en" ? "en-GB" : "uk-UA", {
    style: "currency", currency: "UAH",
  }).format(Number(value));
  const signedIn = () => Boolean(tokens.access || tokens.refresh);

  let cart = null;
  let favorites = null;
  let orders = null;
  let busy = false;
  const errors = {};
  const loadRevision = {};

  function make(tag, text = "", className = "") {
    const element = document.createElement(tag);
    element.textContent = text;
    if (className) element.className = className;
    return element;
  }

  function button(label, action, id, className = "btn btn-white") {
    const element = make("button", label, className);
    element.type = "button";
    element.dataset.purchaseAction = action;
    element.dataset.id = id;
    return element;
  }

  function link(label, href, className = "") {
    const element = make("a", label, className);
    element.href = href;
    return element;
  }

  function actions(product) {
    const wrapper = make("div", "", "purchase-actions");
    const add = button(product.stock ? t("У кошик", "Add to cart") : t("Немає в наявності", "Out of stock"),
      "add", product.id, "btn btn-orange");
    add.dataset.stock = product.stock;
    add.disabled = !product.stock;
    const save = button("♡", "favorite", product.id);
    wrapper.append(add, save);
    markFavorite(save);
    return wrapper;
  }

  function markFavorite(element) {
    const saved = favorites?.some(item => item.product.id === Number(element.dataset.id)) ?? false;
    const label = saved ? t("Прибрати з обраного", "Remove from favorites") : t("Додати в обране", "Save to favorites");
    element.textContent = saved ? "♥" : "♡";
    element.setAttribute("aria-pressed", String(saved));
    element.setAttribute("aria-label", label);
    element.title = label;
  }

  function mount(panel, key, nodes) {
    if (!panel) return;
    let content = panel.querySelector("[data-purchase-content]");
    if (!content) {
      content = make("div", "", "purchase-list");
      content.dataset.purchaseContent = "";
      panel.insertBefore(content, panel.querySelector(".panel-foot"));
    }
    const placeholder = panel.querySelector(".panel-empty, .account-empty");
    const footer = panel.querySelector(".panel-foot");
    const hasContent = nodes.length > 0 || errors[key];
    if (placeholder) placeholder.hidden = Boolean(hasContent);
    if (footer) footer.hidden = Boolean(hasContent);
    content.hidden = !hasContent;
    content.replaceChildren(...nodes);
    if (errors[key]) {
      const alert = make("p", errors[key], "form-error");
      alert.setAttribute("role", "alert");
      content.prepend(alert);
    }
  }

  function renderCart() {
    const items = cart?.items ?? [];
    const count = items.reduce((total, item) => total + item.quantity, 0);
    document.querySelectorAll('[data-panel-open="cart"]').forEach(trigger => {
      let badge = trigger.querySelector(".purchase-count");
      if (!badge) {
        trigger.classList.add("purchase-cart-trigger");
        badge = make("span", "", "purchase-count");
        badge.setAttribute("aria-hidden", "true");
        trigger.append(badge);
      }
      badge.hidden = !count;
      badge.textContent = count;
      trigger.setAttribute("aria-label", count ? t(`Кошик: ${count}`, `Cart: ${count}`) : t("Кошик", "Cart"));
    });
    const rows = items.map(item => {
      const row = make("div", "", "purchase-row");
      const controls = make("div", "", "purchase-actions");
      const quantity = make("input");
      quantity.type = "number";
      quantity.min = "1";
      quantity.max = item.product.stock || "";
      quantity.value = item.quantity;
      quantity.dataset.cartQuantity = item.id;
      quantity.setAttribute("aria-label", t("Кількість", "Quantity"));
      controls.append(quantity, button(t("Прибрати", "Remove"), "remove", item.id));
      row.append(link(item.product.name, `product.html?id=${item.product.id}`),
        make("strong", money(item.subtotal)), controls);
      return row;
    });
    if (items.length) {
      const summary = make("div", "", "purchase-summary");
      summary.append(make("strong", t("Разом: ", "Total: ") + money(cart.total)),
        link(t("Оформити замовлення", "Checkout"), "checkout.html", "btn btn-orange"),
        button(t("Очистити кошик", "Clear cart"), "clear", 0));
      rows.push(summary);
    }
    mount(cartPanel, "cart", rows);

    const checkoutSummary = document.querySelector("[data-checkout-summary]");
    if (checkoutSummary) {
      checkoutSummary.textContent = count
        ? t(`Товарів: ${count}. Разом: `, `${count} items. Total: `) + money(cart.total)
        : t("Кошик порожній.", "Your cart is empty.");
      checkoutForm.querySelector('[type="submit"]').disabled = !count || busy;
    }
  }

  function renderFavorites() {
    const rows = (favorites ?? []).map(item => {
      const row = make("div", "", "purchase-row");
      row.append(link(item.product.name, `product.html?id=${item.product.id}`),
        make("strong", money(item.product.price)),
        button(t("Прибрати", "Remove"), "unfavorite", item.product.id));
      return row;
    });
    mount(favoritesPanel, "favorites", rows);
    mount(profileFavorites, "favorites", rows.map(row => row.cloneNode(true)));
    document.querySelectorAll('[data-purchase-action="favorite"]').forEach(markFavorite);
  }

  function renderOrders() {
    const labels = {
      new: t("Нове", "New"), confirmed: t("Підтверджене", "Confirmed"),
      shipped: t("Відправлене", "Shipped"), delivered: t("Доставлене", "Delivered"),
      cancelled: t("Скасоване", "Cancelled"),
    };
    const rows = (orders ?? []).map(order => {
      const row = make("details", "", "purchase-row order-details");
      const summary = make("summary", t(`Замовлення №${order.id}`, `Order #${order.id}`)
        + ` · ${labels[order.status]} · ${money(order.total)}`);
      const items = make("ul");
      order.items.forEach(item => items.append(make("li",
        `${item.name} × ${item.quantity} · ${money(item.price)}`)));
      row.append(summary, items);
      row.append(make("p", order.delivery_method === "pickup" ? t("Самовивіз", "Pickup")
        : t("Нова пошта", "Nova Poshta") + `: ${order.city}, ${order.np_branch}`));
      if (["new", "confirmed"].includes(order.status)) {
        row.append(button(t("Скасувати замовлення", "Cancel order"), "cancel", order.id));
      }
      return row;
    });
    const placed = Number(new URLSearchParams(location.search).get("placed"));
    if (orders?.some(order => order.id === placed)) {
      const confirmation = make("p", t(`Замовлення №${placed} оформлено.`, `Order #${placed} placed.`), "success");
      confirmation.setAttribute("role", "status");
      rows.unshift(confirmation);
    }
    mount(orderPanel, "orders", rows);
  }

  const domains = {
    cart: ["/cart", renderCart, data => { cart = data; }],
    favorites: ["/favorites", renderFavorites, data => { favorites = data; }],
    orders: ["/orders", renderOrders, (data, buyer) => {
      orders = data.filter(order => order.user === buyer.id);
    }],
  };

  async function load(key) {
    if (!signedIn()) return;
    const [path, render, setData] = domains[key];
    const revision = (loadRevision[key] ?? 0) + 1;
    loadRevision[key] = revision;
    try {
      const result = key === "orders"
        ? await Promise.all([api(path), api("/auth/me")])
        : [await api(path)];
      if (loadRevision[key] !== revision) return;
      setData(...result);
      delete errors[key];
    } catch {
      if (loadRevision[key] !== revision) return;
      errors[key] = t("Не вдалося завантажити дані. Спробуйте оновити сторінку.",
        "Could not load the data. Try reloading the page.");
    }
    render();
  }

  const operations = {
    add: id => ["cart", "/cart/items", "POST", {product: id, quantity: 1}],
    favorite: id => favorites?.some(item => item.product.id === id)
      ? operations.unfavorite(id) : ["favorites", "/favorites", "POST", {product: id}],
    unfavorite: id => ["favorites", `/favorites/${id}`, "DELETE"],
    remove: id => ["cart", `/cart/items/${id}`, "DELETE"],
    clear: () => ["cart", "/cart", "DELETE"],
    cancel: id => ["orders", `/orders/${id}/status`, "PATCH", {status: "cancelled"}],
  };

  async function change(key, path, method, body) {
    if (busy) return;
    busy = true;
    try {
      await api(path, {method, body});
      await load(key);
    } catch (error) {
      errors[key] = Object.values(error.details ?? {}).flat().join(" ") || error.message;
      domains[key][1]();
      if (key === "cart" || key === "favorites") setPanel(key);
    } finally {
      busy = false;
    }
  }

  document.addEventListener("click", event => {
    const trigger = event.target.closest("[data-purchase-action]");
    if (!trigger || trigger.disabled) return;
    const action = trigger.dataset.purchaseAction;
    const [key, path, method, body] = operations[action](Number(trigger.dataset.id));
    if (!signedIn() || action === "add") setPanel(key);
    if (signedIn()) change(key, path, method, body);
  });

  document.addEventListener("change", event => {
    const quantity = event.target.closest("[data-cart-quantity]");
    if (!quantity) return;
    if (!quantity.checkValidity() || !quantity.value) {
      renderCart();
      return;
    }
    change("cart", `/cart/items/${quantity.dataset.cartQuantity}`, "PATCH", {
      quantity: Number(quantity.value),
    });
  });

  document.addEventListener("langchange", () => {
    renderCart();
    renderFavorites();
    renderOrders();
  });

  if (checkoutForm) {
    if (!signedIn()) location.replace("login.html");
    const delivery = checkoutForm.elements.delivery_method;
    const shipping = checkoutForm.querySelector("[data-shipping-fields]");
    const updateShipping = () => {
      const ships = delivery.value === "nova_poshta";
      shipping.hidden = !ships;
      shipping.querySelectorAll("input").forEach(input => {
        input.required = ships;
        input.disabled = !ships;
      });
    };
    delivery.addEventListener("change", updateShipping);
    updateShipping();

    if (signedIn()) {
      api("/auth/me").then(user => {
        const name = checkoutForm.elements.full_name;
        const phone = checkoutForm.elements.phone;
        if (!name.value) name.value = [user.first_name, user.last_name].filter(Boolean).join(" ");
        if (!phone.value) phone.value = user.phone || "";
      }).catch(() => {});
    }
    checkoutForm.addEventListener("submit", async event => {
      event.preventDefault();
      if (busy || !cart?.items.length) return;
      busy = true;
      const submit = checkoutForm.querySelector('[type="submit"]');
      submit.disabled = true;
      try {
        const order = await api("/orders", {method: "POST", body: formData(checkoutForm)});
        location.href = `profile.html?placed=${order.id}#orders`;
      } catch (error) {
        showErrors(checkoutForm, error);
        if (error.status === 409) await load("cart");
      } finally {
        busy = false;
        submit.disabled = !cart?.items.length;
      }
    });
  }

  if (signedIn()) {
    load("cart");
    load("favorites");
    if (orderPanel) load("orders");
  } else if (checkoutForm) {
    renderCart();
  }

  return {actions};
})();
