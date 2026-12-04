(() => {
  const form = document.querySelector("[data-checkout-form]");
  const city = form.elements.city;
  const citySelection = form.elements.city_selection;
  const branch = form.elements.np_branch;
  const kind = form.elements.nova_poshta_kind;
  const method = form.elements.delivery_method;
  const pointLabel = form.querySelector("[data-point-label]");
  const pointSummary = form.querySelector("[data-selected-point]");
  const mapToggle = form.querySelector("[data-point-map-toggle]");
  const mapToggleLabel = mapToggle.querySelector("span");
  const mapCityHelp = form.querySelector("[data-map-city-help]");
  const mapPanel = form.querySelector("[data-point-map]");
  const mapCanvas = form.querySelector("[data-map-canvas]");
  const mapStatus = form.querySelector("[data-map-status]");
  let cityId = "";
  let map;
  let markers;
  let mapPoints = [];
  const visibleMarkers = new Map();
  const lockerPages = new Map();
  const maxVisibleMarkers = 180;
  let selectedPoint = null;
  let mapVersion = 0;
  let mapTimer;

  function pointsUrl(term, limit = 12) {
    if (!cityId) return "";
    return "/delivery/branches?" + new URLSearchParams({
      city: cityId, q: term, kind: kind.value, limit,
    });
  }

  function localizeDelivery() {
    const locker = kind.value === "locker";
    const shipping = method.value === "nova_poshta";
    branch.disabled = !shipping || !cityId;
    city.setCustomValidity(shipping && city.value && !cityId
      ? t("Виберіть місто зі списку.", "Choose a city from the list.", "请从列表中选择城市。")
      : "");
    pointSummary.hidden = !shipping || !selectedPoint;
    pointSummary.textContent = selectedPoint
      ? t("Обрано: ", "Selected: ", "已选择：") + selectedPoint.name
      : "";
    pointLabel.textContent = locker
      ? t("Поштомат Нової пошти", "Nova Post parcel locker", "Nova Post 自提柜")
      : t("Відділення Нової пошти", "Nova Post branch", "Nova Post 网点");
    city.placeholder = t("Почніть вводити назву міста", "Start typing your city", "输入城市名称");
    branch.placeholder = locker
      ? t("Номер або адреса поштомата", "Locker number or address", "自提柜编号或地址")
      : t("Номер або адреса відділення", "Branch number or address", "网点编号或地址");
    mapCanvas.setAttribute("aria-label", t("Карта поштоматів", "Parcel locker map", "自提柜地图"));
    mapToggle.hidden = !locker;
    mapToggle.disabled = !cityId;
    mapCityHelp.hidden = !locker || Boolean(cityId);
    mapToggle.setAttribute("aria-expanded", String(!mapPanel.hidden));
    mapToggleLabel.textContent = mapPanel.hidden
      ? t("Показати поштомати на карті", "Show parcel lockers on the map", "在地图上查看自提柜")
      : t("Сховати карту", "Hide map", "隐藏地图");
  }

  function clearMap() {
    clearTimeout(mapTimer);
    mapVersion += 1;
    map?.remove();
    map = null;
    markers = null;
    mapPoints = [];
    visibleMarkers.clear();
    mapCanvas.hidden = true;
  }

  function closeMap() {
    clearMap();
    mapPanel.hidden = true;
    localizeDelivery();
  }

  function choosePoint(point) {
    selectedPoint = point;
    branch.value = point.name;
    branches.clear();
    localizeDelivery();
    for (const marker of markers?.getLayers() ?? []) {
      const selected = marker.options.pointId === point.id;
      if (marker.options.selected !== selected) {
        marker.options.selected = selected;
        marker.setIcon(lockerIcon(selected));
      }
    }
  }

  function lockerIcon(selected) {
    return window.L.divIcon({
      className: selected ? "checkout-locker-marker is-selected" : "checkout-locker-marker",
      iconSize: [20, 20], iconAnchor: [10, 10],
    });
  }

  function renderVisibleMarkers() {
    if (!map || !markers) return;
    const bounds = map.getBounds().pad(.1);
    const center = map.getCenter();
    const nearby = mapPoints.filter(point => bounds.contains(point.coordinates));
    if (nearby.length > maxVisibleMarkers) {
      const distance = point => point.id === selectedPoint?.id
        ? -1
        : (point.coordinates[0] - center.lat) ** 2 + (point.coordinates[1] - center.lng) ** 2;
      nearby.sort((first, second) => distance(first) - distance(second));
      nearby.length = maxVisibleMarkers;
    }
    const visibleIds = new Set(nearby.map(point => point.id));
    for (const [id, marker] of visibleMarkers) {
      if (visibleIds.has(id)) continue;
      markers.removeLayer(marker);
      visibleMarkers.delete(id);
    }
    const leaflet = window.L;
    for (const point of nearby) {
      if (visibleMarkers.has(point.id)) continue;
      const caption = document.createElement("span");
      caption.textContent = point.name;
      const selected = selectedPoint?.id === point.id;
      const marker = leaflet.marker(point.coordinates, {
        icon: lockerIcon(selected), title: point.name, pointId: point.id, selected,
      })
        .addTo(markers)
        .bindTooltip(caption)
        .on("click", () => choosePoint(point));
      visibleMarkers.set(point.id, marker);
    }
  }

  function drawMap(points, fit) {
    mapPoints = points;
    if (!points.length) {
      renderVisibleMarkers();
      return;
    }
    mapCanvas.hidden = false;
    const leaflet = window.L;
    if (!map) {
      map = leaflet.map(mapCanvas, {scrollWheelZoom: false});
      leaflet.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 19,
        attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
      }).once("tileerror", () => {
        mapStatus.textContent = t("Підкладка карти недоступна. Можна натиснути позначку або вибрати зі списку.",
          "Map tiles are unavailable. Choose a pin or use the list.", "地图底图暂不可用，请选择标记或使用列表。");
      }).addTo(map);
      markers = leaflet.layerGroup().addTo(map);
      map.on("moveend", renderVisibleMarkers);
      fit = true;
    }
    if (fit) {
      if (selectedPoint?.coordinates) {
        map.setView(selectedPoint.coordinates, 15, {animate: false});
      } else {
        map.fitBounds(points.map(point => point.coordinates), {
          padding: [24, 24], maxZoom: 15, animate: false,
        });
      }
    }
    renderVisibleMarkers();
  }

  function fetchLockerPage(term, page) {
    const query = new URLSearchParams({city: cityId, q: term, page});
    const url = "/delivery/lockers?" + query;
    if (!lockerPages.has(url)) {
      if (lockerPages.size >= 24) lockerPages.delete(lockerPages.keys().next().value);
      lockerPages.set(url, api(url).catch(error => {
        lockerPages.delete(url);
        throw error;
      }));
    }
    return lockerPages.get(url);
  }

  async function loadMap(term = "") {
    clearTimeout(mapTimer);
    const request = ++mapVersion;
    if (!window.L) {
      mapStatus.textContent = t("Карта недоступна. Виберіть поштомат зі списку.",
        "The map is unavailable. Select a parcel locker from the list.", "地图暂不可用，请从列表中选择自提柜。");
      return;
    }
    mapStatus.textContent = t("Шукаємо поштомати…", "Finding parcel lockers…", "正在查找自提柜…");
    try {
      const points = new Map();
      let page = 1;
      let shouldFit = true;
      while (page !== null) {
        const result = await fetchLockerPage(term, page);
        if (request !== mapVersion) return;
        for (const point of result.results) points.set(point.id, point);
        if (selectedPoint?.coordinates && !points.has(selectedPoint.id)) {
          points.set(selectedPoint.id, selectedPoint);
        }
        drawMap([...points.values()], shouldFit);
        if (points.size) shouldFit = false;
        page = result.next_page;
      }
      mapStatus.textContent = points.size
        ? t("Наблизьте потрібний район і натисніть на позначку. Можна шукати за номером або вулицею.",
          "Zoom into the area and select a pin, or search by number or street.", "放大目标区域并点击标记，或按编号或街道搜索。")
        : t("За цим запитом немає поштоматів із координатами.",
          "No parcel lockers with coordinates matched the search.", "未找到带坐标的匹配自提柜。");
    } catch {
      if (request !== mapVersion) return;
      mapStatus.textContent = t("Не вдалося завантажити всі позначки. Спробуйте пошук за номером або вулицею.",
        "Could not load every pin. Try searching by number or street.", "未能加载所有标记，请尝试按编号或街道搜索。");
    }
  }

  function openMap() {
    mapPanel.hidden = false;
    localizeDelivery();
    loadMap();
  }

  function showCityPoints() {
    if (kind.value === "locker") openMap();
    else branches.search();
  }

  function lookup(input, type, path, selected) {
    const paginated = type === "city";
    const list = form.querySelector("[data-" + type + "-suggestions]");
    const status = document.getElementById(type + "-directory-status");
    let timer;
    let generation = 0;

    function clear() {
      clearTimeout(timer);
      generation += 1;
      list.replaceChildren();
      list.hidden = true;
      status.hidden = true;
    }

    function showStatus(message) {
      status.textContent = message;
      status.hidden = false;
    }

    async function load(url, request, more) {
      try {
        const data = await api(url);
        if (request !== generation) return;
        const rows = paginated ? data.results : data;
        more?.remove();
        let firstNewOption;
        for (const entry of rows) {
          const option = document.createElement("button");
          option.type = "button";
          option.textContent = entry.name;
          if (entry.region) {
            const region = document.createElement("span");
            region.className = "delivery-suggestion-region";
            region.textContent = entry.region;
            option.append(region);
          }
          option.addEventListener("click", () => {
            input.value = entry.name;
            clear();
            selected(entry);
          });
          list.append(option);
          firstNewOption ??= option;
        }
        if (paginated && data.next_page) {
          const next = document.createElement("button");
          next.type = "button";
          next.className = "delivery-suggestion-more";
          next.textContent = t("Показати ще", "Show more", "显示更多");
          next.addEventListener("click", () => {
            next.disabled = true;
            load(path(input.value.trim(), data.next_page), request, next);
          });
          list.append(next);
        }
        list.hidden = !list.childElementCount;
        status.hidden = true;
        if (more) (firstNewOption ?? input).focus();
        if (list.hidden) showStatus(paginated
          ? t("Збігів немає. Спробуйте іншу назву.", "No matches. Try another name.", "无匹配结果，请尝试其他名称。")
          : t("Збігів немає. Можна ввести вручну.", "No matches. You can enter it manually.", "未找到匹配项。可手动输入。"));
      } catch {
        if (request === generation) {
          if (more) more.disabled = false;
          showStatus(paginated
            ? t("Не вдалося завантажити міста. Спробуйте ще раз.", "Could not load cities. Try again.", "无法加载城市，请重试。")
            : t("Довідник недоступний. Введіть дані вручну.", "The directory is unavailable. Enter the details manually.", "目录暂时不可用，请手动输入。"));
        }
      }
    }

    function search() {
      clear();
      const url = path(input.value.trim());
      if (!url) return;
      const request = generation;
      timer = setTimeout(() => load(url, request), 275);
    }

    input.addEventListener("keydown", event => {
      if (event.key === "ArrowDown" && !list.hidden) {
        event.preventDefault();
        list.querySelector("button")?.focus();
      }
    });
    [input, list].forEach(element => element.addEventListener("keydown", event => {
      if (event.key === "Escape") {
        clear();
        input.focus();
      }
    }));
    return {clear, search};
  }

  const cities = lookup(city, "city", (term, page = 1) => term
    ? "/delivery/cities?" + new URLSearchParams({q: term, page})
    : "", entry => {
      cityId = entry.id;
      citySelection.value = entry.selection;
      localizeDelivery();
      if (kind.value === "branch") branch.focus();
      else city.focus();
      showCityPoints();
    });
  const branches = lookup(branch, "branch", pointsUrl, choosePoint);

  city.addEventListener("input", () => {
    cityId = "";
    citySelection.value = "";
    selectedPoint = null;
    branch.value = "";
    branches.clear();
    closeMap();
    cities.search();
  });
  branch.addEventListener("input", () => {
    selectedPoint = null;
    localizeDelivery();
    branches.search();
    if (!mapPanel.hidden) {
      clearTimeout(mapTimer);
      mapVersion += 1;
      mapTimer = setTimeout(() => loadMap(branch.value.trim()), 400);
    }
  });
  form.querySelector(".checkout-point-options").addEventListener("change", () => {
    branch.value = "";
    selectedPoint = null;
    closeMap();
    if (cityId) showCityPoints();
  });
  method.addEventListener("change", () => {
    cities.clear();
    branches.clear();
    closeMap();
    if (method.value === "nova_poshta" && cityId) {
      if (kind.value === "locker") openMap();
      else if (!branch.value) branches.search();
    }
  });
  mapToggle.addEventListener("click", () => {
    if (!mapPanel.hidden) {
      closeMap();
      return;
    }
    openMap();
  });
  document.addEventListener("langchange", localizeDelivery);
  localizeDelivery();
})();
