const purchase = (() => {
  const cartPanel = document.querySelector('[data-panel="cart"]');
  const favoritesPanel = document.querySelector('[data-panel="favorites"]');
  const orderPanel = document.querySelector('[data-panel-tab="orders"]');
  const cancelDialog = document.querySelector("[data-order-cancel]");
  const profileFavorites = document.querySelector('[data-panel-tab="favorites"]');
  const checkoutForm = document.querySelector("[data-checkout-form]");
  const placedOrderKey = "ly-jess-placed-order";
  const placedOrderId = orderPanel ? Number(sessionStorage.getItem(placedOrderKey)) : 0;
  if (orderPanel) {
    sessionStorage.removeItem(placedOrderKey);
    const url = new URL(location.href);
    if (url.searchParams.has("placed")) {
      url.searchParams.delete("placed");
      history.replaceState(history.state, "", url);
    }
  }
  const money = value => new Intl.NumberFormat(getLocale(), {
    style: "currency", currency: "UAH",
  }).format(Number(value));
  const signedIn = () => Boolean(tokens.access || tokens.refresh);

  let cart = null;
  let favorites = null;
  let orders = null;
  let cancelledOrderId = null;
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

  function quantityControl(value, stock, label, cartItemId = null) {
    const wrapper = make("div", "", "quantity-stepper");
    const field = make("input");
    field.type = "number";
    field.inputMode = "numeric";
    field.min = "1";
    field.max = stock;
    field.step = "1";
    field.value = value;
    field.required = true;
    field.disabled = stock < 1;
    field.setAttribute("aria-label", label);
    if (cartItemId === null) field.dataset.productQuantity = "";
    else field.dataset.cartQuantity = cartItemId;

    const controls = [
      ["−", "-1", t("Зменшити кількість", "Decrease quantity")],
      ["+", "1", t("Збільшити кількість", "Increase quantity")],
    ].map(([symbol, step, name]) => {
      const control = make("button", symbol, "quantity-step");
      control.type = "button";
      control.dataset.quantityStep = step;
      control.setAttribute("aria-label", name);
      return control;
    });
    wrapper.append(controls[0], field, controls[1]);
    updateQuantityControls(field);
    return wrapper;
  }

  function normalizeQuantity(field) {
    const minimum = Number(field.min);
    const maximum = Number(field.max);
    const requested = Number.isFinite(field.valueAsNumber) ? Math.round(field.valueAsNumber) : minimum;
    field.value = Math.min(maximum, Math.max(minimum, requested));
    updateQuantityControls(field);
  }

  function updateQuantityControls(field) {
    const current = field.valueAsNumber || Number(field.min);
    const [minus, plus] = field.parentElement.querySelectorAll("[data-quantity-step]");
    minus.disabled = field.disabled || current <= Number(field.min);
    plus.disabled = field.disabled || current >= Number(field.max);
  }

  function actions(product, withQuantity = false) {
    const wrapper = make("div", "", "purchase-actions purchase-product-actions");
    const add = button(product.stock ? t("У кошик", "Add to cart") : t("Немає в наявності", "Out of stock"),
      "add", product.id, "btn btn-orange");
    add.dataset.stock = product.stock;
    add.disabled = !product.stock;
    const save = button("", "favorite", product.id);
    save.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <use href="img/lucide-heart.svg#heart"></use>
    </svg>`;
    wrapper.append(add, save);
    markFavorite(save);
    if (withQuantity && product.stock) {
      wrapper.classList.add("has-quantity");
      wrapper.prepend(quantityControl(1, product.stock, t("Кількість товару", "Product quantity")));
    }
    return wrapper;
  }

  function markFavorite(element) {
    const saved = favorites?.some(item => item.product.id === Number(element.dataset.id)) ?? false;
    const label = saved ? t("Прибрати з обраного", "Remove from favorites") : t("Додати в обране", "Save to favorites");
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

  function productRow(product, price, note = "") {
    const row = make("div", "", "purchase-row purchase-product-row");
    const url = `product.html?id=${product.id}`;
    const thumb = link("", url, "purchase-thumb");
    thumb.setAttribute("aria-hidden", "true");
    thumb.tabIndex = -1;
    const placeholder = make("span", "", "purchase-photo-placeholder");
    thumb.append(placeholder);
    const path = product.image || product.images?.[0];
    if (path) {
      try {
        const imageUrl = new URL(path, document.baseURI);
        if (["http:", "https:"].includes(imageUrl.protocol)) {
          const photo = make("img");
          photo.alt = "";
          photo.loading = "lazy";
          photo.addEventListener("error", () => photo.remove(), {once: true});
          photo.src = imageUrl.href;
          thumb.append(photo);
        }
      } catch {}
    }

    const details = make("div", "", "purchase-item-info");
    details.append(link(product.name, url, "purchase-item-name"));
    const meta = [product.size, note].filter(Boolean).join(" · ");
    if (meta) details.append(make("span", meta, "purchase-item-meta"));
    details.append(make("strong", money(price), "purchase-item-price"));
    row.append(thumb, details);
    return {row, details};
  }

  function renderCheckout(items, count) {
    const summary = document.querySelector("[data-checkout-summary]");
    if (!summary) return;
    const list = document.querySelector("[data-checkout-items]");
    list.replaceChildren(...items.map(item =>
      productRow(item.product, item.subtotal, `${item.quantity} × ${money(item.product.price)}`).row
    ));
    summary.textContent = count ? t("Разом: ", "Total: ") + money(cart.total)
      : t("Кошик порожній.", "Your cart is empty.");
    checkoutForm.querySelector('[type="submit"]').disabled = !count || busy;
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
      trigger.setAttribute("aria-label", count ? t(`Кошик: ${count}`, `Cart: ${count}`, `购物车：${count}`) : t("Кошик", "Cart"));
    });
    const rows = items.map(item => {
      const {row, details} = productRow(item.product, item.subtotal);
      const controls = make("div", "", "purchase-actions purchase-row-actions");
      const quantity = quantityControl(
        item.quantity, item.product.stock, t("Кількість", "Quantity"), item.id,
      );
      controls.append(quantity, button(t("Прибрати", "Remove"), "remove", item.id, "purchase-remove"));
      details.append(controls);
      return row;
    });
    const focused = document.activeElement;
    const focusedField = focused?.closest(".quantity-stepper")?.querySelector("[data-cart-quantity]");
    mount(cartPanel, "cart", rows);
    if (focusedField) {
      const field = cartPanel?.querySelector(`[data-cart-quantity="${focusedField.dataset.cartQuantity}"]`);
      const step = focused.dataset.quantityStep;
      const stepButton = step && field?.parentElement.querySelector(`[data-quantity-step="${step}"]:not(:disabled)`);
      (stepButton || field)?.focus({preventScroll: true});
    }
    if (cartPanel) {
      let summary = cartPanel.querySelector("[data-cart-summary]");
      if (!summary && rows.length) {
        summary = make("div", "", "purchase-summary cart-summary");
        summary.dataset.cartSummary = "";
        cartPanel.append(summary);
      }
      if (summary) {
        summary.hidden = !items.length;
        summary.replaceChildren();
        if (items.length) summary.append(make("strong", t("Разом: ", "Total: ") + money(cart.total)),
          link(t("Оформити замовлення", "Checkout"), "checkout.html", "btn btn-orange"),
          button(t("Очистити кошик", "Clear cart"), "clear", 0, "btn btn-white cart-clear"));
      }
    }
    renderCheckout(items, count);
  }

  function renderFavorites() {
    const rows = (favorites ?? []).map(item => {
      const {row, details} = productRow(item.product, item.product.price);
      details.append(button(t("Прибрати", "Remove"), "unfavorite", item.product.id, "purchase-remove"));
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
      cancelled: t("Скасовано", "Cancelled", "已取消"),
    };
    const rows = (orders ?? []).map(order => {
      const row = make("article", "", "purchase-row order-details");
      row.dataset.orderId = order.id;
      const headline = make("header", "", "order-header");
      const heading = make("h2", t(`Замовлення №${order.id}`, `Order #${order.id}`, `订单 #${order.id}`), "order-heading");
      heading.tabIndex = -1;
      const pickup = order.delivery_method === "pickup";
      const delivery = make("span", pickup ? t("Самовивіз", "Pickup", "自提")
        : t("Нова пошта", "Nova Poshta", "Nova Poshta"), "order-chip order-method");
      const status = make("span", "", "order-chip order-status");
      if (order.status === "cancelled") {
        status.classList.add("is-cancelled");
        status.innerHTML = '<svg class="stroke" viewBox="0 0 24 24" aria-hidden="true"><path d="m6 6 12 12M18 6 6 18"/></svg>';
      }
      status.append(labels[order.status]);
      headline.append(heading, delivery, status, make("strong", money(order.total), "order-total"));
      const items = make("div", "", "order-items");
      items.setAttribute("role", "list");
      order.items.forEach(item => {
        const product = {id: item.product, name: item.name, image: item.image, size: item.size};
        const {row: line} = productRow(product, item.quantity * Number(item.price),
          `${item.quantity} × ${money(item.price)}`);
        line.setAttribute("role", "listitem");
        items.append(line);
      });
      row.append(headline, items);
      const canCancel = ["new", "confirmed"].includes(order.status);
      if (!pickup || canCancel) {
        const footer = make("footer", "", "order-footer");
        if (!pickup) {
          const address = make("dl", "", "order-delivery");
          const branch = order.np_branch.trim();
          const destination = [
            [t("Місто", "City", "城市"), order.city],
            [t("Відділення", "Branch", "网点"), /^\d+$/.test(branch) ? `№${branch}` : branch],
          ];
          destination.forEach(([label, value]) => {
            if (!value) return;
            const field = make("div");
            field.append(make("dt", label), make("dd", value));
            address.append(field);
          });
          footer.append(address);
        }
        if (canCancel) {
          footer.append(button(t("Скасувати замовлення", "Cancel order"), "cancel", order.id));
        }
        row.append(footer);
      }
      return row;
    });
    if (cancelledOrderId !== null) {
      const confirmation = make("p", t(`Замовлення №${cancelledOrderId} скасовано.`,
        `Order #${cancelledOrderId} was cancelled.`, `订单 #${cancelledOrderId} 已取消。`), "success");
      confirmation.setAttribute("role", "status");
      rows.unshift(confirmation);
    } else if (orders?.some(order => order.id === placedOrderId && order.status !== "cancelled")) {
      const confirmation = make("p", t(`Замовлення №${placedOrderId} оформлено.`, `Order #${placedOrderId} placed.`, `订单 #${placedOrderId} 已提交。`), "success");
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
    add: (id, quantity) => ["cart", "/cart/items", "POST", {product: id, quantity}],
    favorite: id => favorites?.some(item => item.product.id === id)
      ? operations.unfavorite(id) : ["favorites", "/favorites", "POST", {product: id}],
    unfavorite: id => ["favorites", `/favorites/${id}`, "DELETE"],
    remove: id => ["cart", `/cart/items/${id}`, "DELETE"],
    clear: () => ["cart", "/cart", "DELETE"],
  };

  async function change(key, path, method, body, trigger) {
    if (busy) return;
    busy = true;
    trigger?.setAttribute("aria-busy", "true");
    try {
      await api(path, {method, body});
      await load(key);
    } catch (error) {
      errors[key] = Object.values(error.details ?? {}).flat().join(" ") || error.message;
      domains[key][1]();
      if (key === "cart" || key === "favorites") setPanel(key);
    } finally {
      busy = false;
      trigger?.removeAttribute("aria-busy");
    }
  }

  if (cancelDialog) {
    const keepOrder = cancelDialog.querySelector("[data-keep-order]");
    const confirm = cancelDialog.querySelector('[type="submit"]');
    const errorMessage = cancelDialog.querySelector(".form-error");
    const confirmLabel = () => t("Так, скасувати", "Yes, cancel order", "确认取消");

    cancelDialog.addEventListener("close", () => { errorMessage.hidden = true; });
    cancelDialog.addEventListener("cancel", event => {
      if (confirm.disabled) event.preventDefault();
    });
    keepOrder.addEventListener("click", () => cancelDialog.close());

    orderPanel.addEventListener("click", event => {
      const trigger = event.target.closest('[data-purchase-action="cancel"]');
      if (!trigger) return;
      if (busy || !signedIn()) return;
      const id = trigger.dataset.id;
      cancelDialog.dataset.orderId = id;
      cancelDialog.querySelector("h2").textContent = t(`Скасувати замовлення №${id}?`,
        `Cancel order #${id}?`, `取消订单 #${id}？`);
      keepOrder.textContent = t("Залишити замовлення", "Keep order", "保留订单");
      confirm.textContent = confirmLabel();
      errorMessage.hidden = true;
      cancelDialog.showModal();
    });

    cancelDialog.querySelector("form").addEventListener("submit", async event => {
      event.preventDefault();
      if (busy || !cancelDialog.open) return;
      const id = Number(cancelDialog.dataset.orderId);
      busy = true;
      confirm.disabled = keepOrder.disabled = true;
      confirm.setAttribute("aria-busy", "true");
      confirm.textContent = t("Скасовуємо…", "Cancelling…", "正在取消…");
      errorMessage.hidden = true;
      try {
        const updated = await api(`/orders/${id}/status`, {method: "PATCH", body: {status: "cancelled"}});
        orders = orders.map(order => order.id === id ? updated : order);
        cancelledOrderId = id;
        cancelDialog.close();
        renderOrders();
        orderPanel.querySelector(`[data-order-id="${id}"] .order-heading`)?.focus({preventScroll: true});
      } catch (error) {
        errorMessage.textContent = error.status ? error.message
          : t("Не вдалося скасувати замовлення. Спробуйте ще раз.",
            "Could not cancel the order. Try again.", "无法取消订单，请重试。");
        errorMessage.hidden = false;
      } finally {
        busy = false;
        confirm.disabled = keepOrder.disabled = false;
        confirm.removeAttribute("aria-busy");
        confirm.textContent = confirmLabel();
      }
    });
  }

  document.addEventListener("click", event => {
    const stepControl = event.target.closest("[data-quantity-step]");
    if (stepControl) {
      const field = stepControl.parentElement.querySelector("input");
      if (stepControl.disabled || (busy && field.hasAttribute("data-cart-quantity"))) return;
      const minimum = Number(field.min);
      const current = field.valueAsNumber || minimum;
      field.value = Math.min(Number(field.max), Math.max(minimum, current + Number(stepControl.dataset.quantityStep)));
      updateQuantityControls(field);
      field.dispatchEvent(new Event("change", {bubbles: true}));
      return;
    }
    const trigger = event.target.closest("[data-purchase-action]");
    if (!trigger || !operations[trigger.dataset.purchaseAction] || trigger.disabled || busy) return;
    const action = trigger.dataset.purchaseAction;
    const field = action === "add" ? trigger.parentElement.querySelector("[data-product-quantity]") : null;
    if (field) normalizeQuantity(field);
    const quantity = field ? Number(field.value) : 1;
    const [key, path, method, body] = operations[action](Number(trigger.dataset.id), quantity);
    if (!signedIn() || action === "add") setPanel(key);
    if (signedIn()) change(key, path, method, body, trigger);
  });

  document.addEventListener("input", event => {
    const field = event.target.closest(".quantity-stepper input");
    if (field) updateQuantityControls(field);
  });

  document.addEventListener("change", event => {
    const quantity = event.target.closest(".quantity-stepper input");
    if (!quantity || quantity.disabled) return;
    if (quantity.hasAttribute("data-product-quantity")) {
      normalizeQuantity(quantity);
      return;
    }
    if (!quantity.checkValidity()) {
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
      submit.setAttribute("aria-busy", "true");
      try {
        const order = await api("/orders", {method: "POST", body: formData(checkoutForm)});
        try {
          sessionStorage.setItem(placedOrderKey, String(order.id));
        } catch {}
        location.href = "profile.html#orders";
      } catch (error) {
        showErrors(checkoutForm, error);
        if (error.status === 409) await load("cart");
      } finally {
        busy = false;
        submit.removeAttribute("aria-busy");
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
