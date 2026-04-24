const CATEGORY_META = {
  eatery: { label: "Eatery", color: "#f97316" },
  sightseeing: { label: "Sightseeing", color: "#0f766e" },
  religious: { label: "Religious", color: "#7c3aed" },
  activity: { label: "Activity", color: "#0284c7" },
  stay: { label: "Stay", color: "#dc2626" },
  other: { label: "Other", color: "#475569" },
};

const STORAGE_KEYS = {
  customPlaces: "mumbai-map.custom-places.v1",
  dayPlans: "mumbai-map.day-plans.v1",
};

const state = {
  map: null,
  areas: null,
  transit: null,
  basePlaces: [],
  customPlaces: loadJson(STORAGE_KEYS.customPlaces, []),
  dayPlans: loadJson(STORAGE_KEYS.dayPlans, {}),
  markers: new Map(),
  stationLayers: [],
  lineLayers: [],
  areaLayer: null,
  userMarker: null,
  draftMarker: null,
  userLocation: null,
  selectedCoords: null,
  activeCategories: new Set(Object.keys(CATEGORY_META)),
  layerVisibility: {
    metro: true,
    local: true,
    stations: true,
    areas: true,
  },
};

function loadJson(key, fallback) {
  try {
    return JSON.parse(localStorage.getItem(key) || "null") ?? fallback;
  } catch {
    return fallback;
  }
}

function saveJson(key, value) {
  localStorage.setItem(key, JSON.stringify(value));
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function formatDistance(value) {
  return `${Number(value).toFixed(2)} km`;
}

function formatRating(value) {
  return value == null ? "N/A" : Number(value).toFixed(1);
}

function todayIso() {
  return new Date().toISOString().slice(0, 10);
}

function allPlaces() {
  return [...state.basePlaces, ...state.customPlaces];
}

function homePlace() {
  return allPlaces().find((place) => place.isHome);
}

function placeById(id) {
  return allPlaces().find((place) => place.id === id);
}

function haversineKm(lat1, lng1, lat2, lng2) {
  const radius = 6371;
  const toRad = (value) => (value * Math.PI) / 180;
  const dLat = toRad(lat2 - lat1);
  const dLng = toRad(lng2 - lng1);
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLng / 2) ** 2;
  return radius * (2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a)));
}

function computeNearestStations(lat, lng) {
  const ranked = state.transit.stations
    .map((station) => ({
      ...station,
      distanceKm: haversineKm(lat, lng, station.lat, station.lng),
    }))
    .sort((left, right) => left.distanceKm - right.distanceKm);

  return {
    overall: ranked[0],
    metro: ranked.find((station) => station.mode === "metro"),
    local: ranked.find((station) => station.mode === "local"),
  };
}

function enrichCustomPlace(place) {
  const home = homePlace();
  const nearest = computeNearestStations(place.lat, place.lng);
  return {
    ...place,
    rating: place.rating === "" ? null : place.rating,
    distanceFromHomeKm: home ? Number(haversineKm(place.lat, place.lng, home.lat, home.lng).toFixed(2)) : null,
    nearestStation: {
      id: nearest.overall.id,
      name: nearest.overall.name,
      mode: nearest.overall.mode,
      systems: nearest.overall.systems,
      distanceKm: Number(nearest.overall.distanceKm.toFixed(2)),
    },
  };
}

function markerIcon(color) {
  return L.divIcon({
    className: "",
    html: `<span class="custom-marker" style="background:${color}"></span>`,
    iconSize: [18, 18],
    iconAnchor: [9, 9],
  });
}

function emojiIcon(className, glyph) {
  return L.divIcon({
    className: "",
    html: `<span class="${className}">${glyph}</span>`,
    iconSize: [28, 28],
    iconAnchor: [14, 14],
  });
}

function placePopupHtml(place) {
  const nearest = place.nearestStation;
  return `
    <div class="tooltip-title">${escapeHtml(place.name)}</div>
    <p class="tooltip-line"><strong>Type:</strong> ${escapeHtml(place.category)}</p>
    <p class="tooltip-line"><strong>Area:</strong> ${escapeHtml(place.area)}</p>
    <p class="tooltip-line"><strong>From home:</strong> ${place.distanceFromHomeKm != null ? formatDistance(place.distanceFromHomeKm) : "N/A"}</p>
    <p class="tooltip-line"><strong>Nearest station:</strong> ${escapeHtml(nearest.name)} (${formatDistance(nearest.distanceKm)})</p>
  `;
}

function detailHtml(place) {
  const nearest = place.nearestStation;
  const youDistance =
    state.userLocation != null
      ? formatDistance(haversineKm(place.lat, place.lng, state.userLocation.lat, state.userLocation.lng))
      : "Enable location";
  return `
    <h3>${escapeHtml(place.name)}</h3>
    <p class="muted">${escapeHtml(place.category)} in ${escapeHtml(place.area)}</p>
    <div class="detail-grid">
      <div class="detail-pill"><strong>Rating</strong><br />${formatRating(place.rating)}</div>
      <div class="detail-pill"><strong>Price</strong><br />${escapeHtml(place.pricePoint || "N/A")}</div>
      <div class="detail-pill"><strong>From Home</strong><br />${place.distanceFromHomeKm != null ? formatDistance(place.distanceFromHomeKm) : "N/A"}</div>
      <div class="detail-pill"><strong>From You</strong><br />${youDistance}</div>
    </div>
    <div class="detail-meta">
      <p><strong>Nearest station:</strong> ${escapeHtml(nearest.name)} (${escapeHtml(nearest.mode)})</p>
      <p><strong>Station distance:</strong> ${formatDistance(nearest.distanceKm)} via ${escapeHtml(nearest.systems.join(", "))}</p>
      <p><strong>Coordinate source:</strong> ${escapeHtml(place.coordinateSource.replaceAll("-", " "))}</p>
    </div>
    <p>${escapeHtml(place.famousFor || "No note added yet.")}</p>
  `;
}

function stationDetailHtml(station) {
  return `
    <h3>${escapeHtml(station.name)}</h3>
    <p class="muted">${escapeHtml(station.mode === "metro" ? "Metro station" : "Mumbai local station")}</p>
    <div class="detail-meta">
      <p><strong>Lines:</strong> ${escapeHtml(station.systems.join(", "))}</p>
    </div>
  `;
}

function locationHtml(location, nearest) {
  return `
    <h3>You are on the map</h3>
    <p class="muted">Live location is only used in your browser on this device.</p>
    <div class="detail-grid">
      <div class="detail-pill"><strong>Nearest overall</strong><br />${escapeHtml(nearest.overall.name)}</div>
      <div class="detail-pill"><strong>Overall distance</strong><br />${formatDistance(nearest.overall.distanceKm)}</div>
      <div class="detail-pill"><strong>Nearest metro</strong><br />${escapeHtml(nearest.metro?.name || "N/A")}</div>
      <div class="detail-pill"><strong>Nearest local</strong><br />${escapeHtml(nearest.local?.name || "N/A")}</div>
    </div>
    <div class="detail-meta">
      <p><strong>Latitude:</strong> ${location.lat.toFixed(5)}</p>
      <p><strong>Longitude:</strong> ${location.lng.toFixed(5)}</p>
      <p><strong>Metro distance:</strong> ${nearest.metro ? formatDistance(nearest.metro.distanceKm) : "N/A"}</p>
      <p><strong>Local distance:</strong> ${nearest.local ? formatDistance(nearest.local.distanceKm) : "N/A"}</p>
    </div>
  `;
}

function updateDetail(html) {
  document.getElementById("detail-card").innerHTML = html;
}

function renderStats() {
  const places = allPlaces();
  const planned = (state.dayPlans[activePlanDate()] || []).length;
  const custom = state.customPlaces.length;
  const html = [
    ["Places", places.filter((place) => !place.isHome).length],
    ["Stations", state.transit.stations.length],
    ["Saved Today", planned],
    ["My Added", custom],
  ]
    .map(
      ([label, value]) => `
        <article class="stat-card">
          <p class="stat-value">${value}</p>
          <p class="stat-label">${label}</p>
        </article>
      `
    )
    .join("");
  document.getElementById("stats-row").innerHTML = html;
}

function renderCategoryFilters() {
  const root = document.getElementById("category-filters");
  root.innerHTML = Object.entries(CATEGORY_META)
    .map(
      ([key, meta]) => `
        <button class="category-chip ${state.activeCategories.has(key) ? "active" : ""}" data-category="${key}" type="button">
          ${escapeHtml(meta.label)}
        </button>
      `
    )
    .join("");
}

function renderLayerToggles() {
  const root = document.getElementById("layer-toggles");
  root.innerHTML = [
    ["metro", "Metro"],
    ["local", "Local"],
    ["stations", "Stations"],
    ["areas", "Areas"],
  ]
    .map(
      ([key, label]) => `
        <button class="toggle-chip ${state.layerVisibility[key] ? "active" : ""}" data-layer="${key}" type="button">
          ${label}
        </button>
      `
    )
    .join("");
}

function renderLineLegend() {
  const root = document.getElementById("line-legend");
  root.innerHTML = state.transit.lines
    .map(
      (line) => `
        <button class="line-chip" data-line-id="${escapeHtml(line.id)}" type="button">
          <span class="legend-swatch" style="background:${escapeHtml(line.color)}"></span>
          ${escapeHtml(line.name)}
        </button>
      `
    )
    .join("");
}

function activePlanDate() {
  return document.getElementById("plan-date").value || todayIso();
}

function renderPlan() {
  const date = activePlanDate();
  const ids = state.dayPlans[date] || [];
  const places = ids.map(placeById).filter(Boolean);
  const summary = document.getElementById("plan-summary");
  const list = document.getElementById("plan-list");

  if (!places.length) {
    summary.textContent = "No places saved for this day yet.";
    list.innerHTML = "";
    renderStats();
    return;
  }

  const sorted = [...places].sort((left, right) => (left.distanceFromHomeKm ?? 0) - (right.distanceFromHomeKm ?? 0));
  const total = sorted.reduce((sum, place) => sum + (place.distanceFromHomeKm ?? 0), 0);
  summary.innerHTML = `
    <strong>${sorted.length} stops</strong><br />
    Average distance from home: ${formatDistance(total / sorted.length)}
  `;
  list.innerHTML = sorted
    .map(
      (place) => `
        <article class="plan-card">
          <h3>${escapeHtml(place.name)}</h3>
          <div class="place-meta">
            <span>${escapeHtml(place.area)}</span>
            <span>${place.distanceFromHomeKm != null ? formatDistance(place.distanceFromHomeKm) : "N/A"} from home</span>
          </div>
          <div class="plan-actions">
            <button class="small-button" data-show-place="${escapeHtml(place.id)}" type="button">Show</button>
            <button class="small-button" data-remove-plan="${escapeHtml(place.id)}" type="button">Remove</button>
          </div>
        </article>
      `
    )
    .join("");
  renderStats();
}

function renderPlaceList() {
  const root = document.getElementById("place-list");
  const term = document.getElementById("place-search").value.trim().toLowerCase();
  const filtered = allPlaces()
    .filter((place) => !place.isHome)
    .filter((place) => state.activeCategories.has(place.normalizedCategory))
    .filter((place) => {
      if (!term) return true;
      return [place.name, place.area, place.famousFor]
        .filter(Boolean)
        .some((field) => field.toLowerCase().includes(term));
    })
    .sort((left, right) => (left.distanceFromHomeKm ?? 0) - (right.distanceFromHomeKm ?? 0));

  root.innerHTML = filtered
    .map((place) => {
      const meta = CATEGORY_META[place.normalizedCategory] || CATEGORY_META.other;
      const inPlan = (state.dayPlans[activePlanDate()] || []).includes(place.id);
      return `
        <article class="place-card">
          <div class="place-badge" style="color:${escapeHtml(meta.color)}">${escapeHtml(meta.label)}</div>
          <h3>${escapeHtml(place.name)}</h3>
          <div class="place-meta">
            <span>${escapeHtml(place.area)}</span>
            <span>${place.distanceFromHomeKm != null ? formatDistance(place.distanceFromHomeKm) : "N/A"} from home</span>
            <span>${escapeHtml(place.nearestStation.name)} • ${formatDistance(place.nearestStation.distanceKm)}</span>
          </div>
          <p>${escapeHtml(place.famousFor || "No description yet.")}</p>
          <div class="place-actions">
            <button class="small-button" data-show-place="${escapeHtml(place.id)}" type="button">Show On Map</button>
            <button class="small-button" data-plan-place="${escapeHtml(place.id)}" type="button">${inPlan ? "Added To Day" : "Add To Day"}</button>
          </div>
        </article>
      `;
    })
    .join("");
}

function renderCoordPreview() {
  const root = document.getElementById("coord-preview");
  if (!state.selectedCoords) {
    root.textContent = "No custom pin selected yet.";
    return;
  }
  root.innerHTML = `Draft pin at <strong>${state.selectedCoords.lat.toFixed(5)}, ${state.selectedCoords.lng.toFixed(5)}</strong>`;
}

function renderLocationCard() {
  const root = document.getElementById("location-card");
  if (!state.userLocation) {
    root.innerHTML = "<p class=\"muted\">Allow location access to see your blue marker and the nearest metro or train station.</p>";
    return;
  }
  const nearest = computeNearestStations(state.userLocation.lat, state.userLocation.lng);
  root.innerHTML = locationHtml(state.userLocation, nearest);
}

function buildMap() {
  state.map = L.map("map", {
    zoomControl: true,
    scrollWheelZoom: true,
  }).setView([19.076, 72.8777], 11);

  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
  }).addTo(state.map);

  state.map.on("click", (event) => {
    state.selectedCoords = event.latlng;
    if (!state.draftMarker) {
      state.draftMarker = L.marker(event.latlng, {
        icon: emojiIcon("draft-marker", "+"),
        zIndexOffset: 700,
      }).addTo(state.map);
    } else {
      state.draftMarker.setLatLng(event.latlng).addTo(state.map);
    }
    renderCoordPreview();
  });
}

function buildAreasLayer() {
  state.areaLayer = L.geoJSON(state.areas, {
    style: () => ({
      color: "#8f5c30",
      weight: 1.4,
      opacity: 0.85,
      fillColor: "#f2c38a",
      fillOpacity: 0.12,
      dashArray: "8 6",
    }),
    onEachFeature: (feature, layer) => {
      layer.bindTooltip(feature.properties.name, {
        className: "area-label",
      });
      layer.on("click", () => {
        state.map.fitBounds(layer.getBounds().pad(0.45));
        updateDetail(`
          <h3>${escapeHtml(feature.properties.name)}</h3>
          <p class="muted">Major area overlay</p>
          <div class="detail-meta">
            <p><strong>Mapped places:</strong> ${feature.properties.placeCount}</p>
          </div>
        `);
      });
    },
  }).addTo(state.map);
}

function buildTransitLayers() {
  state.transit.lines.forEach((line) => {
    const layer = L.polyline(
      line.coordinates.map(([lng, lat]) => [lat, lng]),
      {
        color: line.color,
        weight: line.mode === "metro" ? 5 : 4,
        opacity: 0.88,
        dashArray: line.mode === "metro" ? null : "10 7",
      }
    );
    layer.on("click", () => {
      state.map.fitBounds(layer.getBounds().pad(0.35));
      updateDetail(`
        <h3>${escapeHtml(line.name)}</h3>
        <p class="muted">${escapeHtml(line.mode === "metro" ? "Metro corridor" : "Mumbai local corridor")}</p>
        <div class="detail-meta">
          <p><strong>Stations in this overlay:</strong> ${line.stationIds.length}</p>
        </div>
      `);
    });
    state.lineLayers.push({ line, layer });
    layer.addTo(state.map);
  });

  state.transit.stations.forEach((station) => {
    const layer = L.circleMarker([station.lat, station.lng], {
      radius: station.mode === "metro" ? 4.5 : 4,
      weight: 2,
      color: station.mode === "metro" ? "#111827" : "#854d0e",
      fillColor: station.mode === "metro" ? "#eff6ff" : "#fef3c7",
      fillOpacity: 1,
    }).addTo(state.map);
    layer.bindTooltip(
      `<strong>${escapeHtml(station.name)}</strong><br />${escapeHtml(station.systems.join(", "))}`,
      {
        className: "rich-tooltip",
        direction: "top",
      }
    );
    layer.on("click", () => updateDetail(stationDetailHtml(station)));
    state.stationLayers.push({ station, layer });
  });
}

function clearPlaceMarkers() {
  state.markers.forEach((marker) => marker.remove());
  state.markers.clear();
}

function renderPlaceMarkers() {
  clearPlaceMarkers();
  allPlaces().forEach((place) => {
    const meta = CATEGORY_META[place.normalizedCategory] || CATEGORY_META.other;
    const icon = place.isHome
      ? emojiIcon("home-marker", "⌂")
      : markerIcon(meta.color);

    const marker = L.marker([place.lat, place.lng], {
      icon,
      title: place.name,
      zIndexOffset: place.isHome ? 900 : 300,
    }).addTo(state.map);
    marker.bindTooltip(placePopupHtml(place), {
      className: "rich-tooltip",
      direction: "top",
      offset: [0, -10],
      opacity: 1,
    });
    marker.on("click", () => updateDetail(detailHtml(place)));
    state.markers.set(place.id, marker);
  });
  syncVisiblePlaces();
}

function syncVisiblePlaces() {
  allPlaces().forEach((place) => {
    const marker = state.markers.get(place.id);
    if (!marker) return;
    const visible = place.isHome || state.activeCategories.has(place.normalizedCategory);
    if (visible) {
      marker.addTo(state.map);
    } else {
      marker.remove();
    }
  });
}

function syncLayerVisibility() {
  state.lineLayers.forEach(({ line, layer }) => {
    const visible = state.layerVisibility[line.mode];
    if (visible) {
      layer.addTo(state.map);
    } else {
      layer.remove();
    }
  });
  state.stationLayers.forEach(({ layer }) => {
    if (state.layerVisibility.stations) {
      layer.addTo(state.map);
    } else {
      layer.remove();
    }
  });
  if (state.areaLayer) {
    if (state.layerVisibility.areas) {
      state.areaLayer.addTo(state.map);
    } else {
      state.areaLayer.remove();
    }
  }
}

function fitEverything() {
  const layers = [
    ...state.lineLayers.map((entry) => entry.layer),
    ...state.stationLayers.map((entry) => entry.layer),
    ...Array.from(state.markers.values()),
  ];
  if (state.areaLayer) layers.push(state.areaLayer);
  const bounds = L.featureGroup(layers).getBounds();
  if (bounds.isValid()) {
    state.map.fitBounds(bounds.pad(0.08));
  }
}

function showPlace(placeId) {
  const place = placeById(placeId);
  if (!place) return;
  const marker = state.markers.get(place.id);
  state.map.flyTo([place.lat, place.lng], Math.max(state.map.getZoom(), 14), {
    duration: 0.8,
  });
  marker?.openTooltip();
  updateDetail(detailHtml(place));
}

function addPlaceToPlan(placeId) {
  const date = activePlanDate();
  const current = state.dayPlans[date] || [];
  if (!current.includes(placeId)) {
    state.dayPlans[date] = [...current, placeId];
    saveJson(STORAGE_KEYS.dayPlans, state.dayPlans);
  }
  renderPlan();
  renderPlaceList();
}

function removePlaceFromPlan(placeId) {
  const date = activePlanDate();
  state.dayPlans[date] = (state.dayPlans[date] || []).filter((id) => id !== placeId);
  saveJson(STORAGE_KEYS.dayPlans, state.dayPlans);
  renderPlan();
  renderPlaceList();
}

function setUserLocation(lat, lng) {
  state.userLocation = { lat, lng };
  if (!state.userMarker) {
    state.userMarker = L.marker([lat, lng], {
      icon: emojiIcon("me-marker", "•"),
      zIndexOffset: 1000,
    }).addTo(state.map);
  } else {
    state.userMarker.setLatLng([lat, lng]).addTo(state.map);
  }
  state.map.flyTo([lat, lng], Math.max(state.map.getZoom(), 14), { duration: 0.8 });
  renderLocationCard();
}

function requestUserLocation(onSuccess = null) {
  if (!navigator.geolocation) {
    document.getElementById("location-card").innerHTML =
      "<p class=\"muted\">This browser does not support location access.</p>";
    return;
  }
  navigator.geolocation.getCurrentPosition(
    (position) => {
      setUserLocation(position.coords.latitude, position.coords.longitude);
      if (onSuccess) {
        onSuccess({
          lat: position.coords.latitude,
          lng: position.coords.longitude,
        });
      }
    },
    () => {
      document.getElementById("location-card").innerHTML =
        "<p class=\"muted\">Location permission was denied. You can still plan manually.</p>";
    },
    {
      enableHighAccuracy: true,
      timeout: 10000,
      maximumAge: 300000,
    }
  );
}

function createCustomPlaceFromForm(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const coords = state.selectedCoords || state.userLocation;
  if (!coords) {
    document.getElementById("coord-preview").textContent =
      "Pick a point on the map or use your current location first.";
    return;
  }

  const place = enrichCustomPlace({
    id: `custom-${Date.now()}`,
    name: form.querySelector("#place-name").value.trim(),
    category: form.querySelector("#place-category").value,
    normalizedCategory: form.querySelector("#place-category").value,
    area: form.querySelector("#place-area").value.trim(),
    famousFor: form.querySelector("#place-famous").value.trim() || null,
    pricePoint: form.querySelector("#place-price").value.trim() || null,
    rating: form.querySelector("#place-rating").value ? Number(form.querySelector("#place-rating").value) : null,
    lat: Number(coords.lat.toFixed(6)),
    lng: Number(coords.lng.toFixed(6)),
    anchorArea: "Custom",
    coordinateSource: state.selectedCoords ? "user-added-map-pin" : "user-added-current-location",
    color: CATEGORY_META[form.querySelector("#place-category").value].color,
    isHome: false,
  });

  state.customPlaces = [...state.customPlaces, place];
  saveJson(STORAGE_KEYS.customPlaces, state.customPlaces);
  form.reset();
  state.selectedCoords = null;
  state.draftMarker?.remove();
  state.draftMarker = null;
  renderCoordPreview();
  renderPlaceMarkers();
  renderPlaceList();
  renderStats();
  showPlace(place.id);
}

function clearCustomPlaces() {
  state.customPlaces = [];
  saveJson(STORAGE_KEYS.customPlaces, state.customPlaces);
  Object.keys(state.dayPlans).forEach((date) => {
    state.dayPlans[date] = state.dayPlans[date].filter((id) => !id.startsWith("custom-"));
  });
  saveJson(STORAGE_KEYS.dayPlans, state.dayPlans);
  renderPlaceMarkers();
  renderPlan();
  renderPlaceList();
  renderStats();
}

function showCurrentPlanOnMap() {
  const ids = state.dayPlans[activePlanDate()] || [];
  const markers = ids.map((id) => state.markers.get(id)).filter(Boolean);
  if (!markers.length) return;
  const bounds = L.featureGroup(markers).getBounds();
  if (bounds.isValid()) {
    state.map.fitBounds(bounds.pad(0.35));
  }
}

function bindUiEvents() {
  document.getElementById("place-search").addEventListener("input", renderPlaceList);
  document.getElementById("plan-date").value = todayIso();
  document.getElementById("plan-date").addEventListener("change", () => {
    renderPlan();
    renderPlaceList();
  });
  document.getElementById("show-plan").addEventListener("click", showCurrentPlanOnMap);
  document.getElementById("clear-plan").addEventListener("click", () => {
    state.dayPlans[activePlanDate()] = [];
    saveJson(STORAGE_KEYS.dayPlans, state.dayPlans);
    renderPlan();
    renderPlaceList();
  });
  document.getElementById("use-location").addEventListener("click", requestUserLocation);
  document.getElementById("use-current-for-place").addEventListener("click", () => {
    if (!state.userLocation) {
      requestUserLocation((coords) => {
        state.selectedCoords = coords;
        renderCoordPreview();
      });
      return;
    }
    state.selectedCoords = { ...state.userLocation };
    renderCoordPreview();
  });
  document.getElementById("focus-home").addEventListener("click", () => {
    const home = homePlace();
    if (home) showPlace(home.id);
  });
  document.getElementById("clear-custom-places").addEventListener("click", clearCustomPlaces);
  document.getElementById("add-place-form").addEventListener("submit", createCustomPlaceFromForm);

  document.getElementById("category-filters").addEventListener("click", (event) => {
    const button = event.target.closest("[data-category]");
    if (!button) return;
    const category = button.dataset.category;
    if (state.activeCategories.has(category)) {
      state.activeCategories.delete(category);
    } else {
      state.activeCategories.add(category);
    }
    renderCategoryFilters();
    syncVisiblePlaces();
    renderPlaceList();
  });

  document.getElementById("layer-toggles").addEventListener("click", (event) => {
    const button = event.target.closest("[data-layer]");
    if (!button) return;
    const key = button.dataset.layer;
    state.layerVisibility[key] = !state.layerVisibility[key];
    renderLayerToggles();
    syncLayerVisibility();
  });

  document.getElementById("line-legend").addEventListener("click", (event) => {
    const button = event.target.closest("[data-line-id]");
    if (!button) return;
    const line = state.lineLayers.find((entry) => entry.line.id === button.dataset.lineId);
    if (!line) return;
    state.map.fitBounds(line.layer.getBounds().pad(0.35));
    updateDetail(`
      <h3>${escapeHtml(line.line.name)}</h3>
      <p class="muted">${escapeHtml(line.line.mode === "metro" ? "Metro corridor" : "Mumbai local corridor")}</p>
      <div class="detail-meta">
        <p><strong>Stations:</strong> ${line.line.stationIds.length}</p>
      </div>
    `);
  });

  document.getElementById("place-list").addEventListener("click", (event) => {
    const showButton = event.target.closest("[data-show-place]");
    if (showButton) {
      showPlace(showButton.dataset.showPlace);
      return;
    }
    const planButton = event.target.closest("[data-plan-place]");
    if (planButton) {
      addPlaceToPlan(planButton.dataset.planPlace);
    }
  });

  document.getElementById("plan-list").addEventListener("click", (event) => {
    const showButton = event.target.closest("[data-show-place]");
    if (showButton) {
      showPlace(showButton.dataset.showPlace);
      return;
    }
    const removeButton = event.target.closest("[data-remove-plan]");
    if (removeButton) {
      removePlaceFromPlan(removeButton.dataset.removePlan);
    }
  });
}

async function init() {
  const [placesResponse, areasResponse, transitResponse] = await Promise.all([
    fetch("./data/places.json"),
    fetch("./data/mumbai-areas.geojson"),
    fetch("./data/transit.json"),
  ]);

  state.basePlaces = await placesResponse.json();
  state.areas = await areasResponse.json();
  state.transit = await transitResponse.json();

  bindUiEvents();
  buildMap();
  buildAreasLayer();
  buildTransitLayers();
  renderCategoryFilters();
  renderLayerToggles();
  renderLineLegend();
  renderCoordPreview();
  renderPlaceMarkers();
  renderStats();
  renderPlan();
  renderPlaceList();
  renderLocationCard();
  fitEverything();
  updateDetail(detailHtml(homePlace()));

  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("./sw.js").catch(() => {});
  }
}

init().catch((error) => {
  console.error(error);
  updateDetail("<p class=\"muted\">The app failed to load its map data.</p>");
});
