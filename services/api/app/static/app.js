import { createOwnerAdmin } from "./modules/owner-admin.js";

  const statusPill = document.getElementById("statusPill");
  const statsEl = document.getElementById("stats");
  const queueEl = document.getElementById("queue");
  const emptyState = document.getElementById("emptyState");
  const mapError = document.getElementById("mapError");
  const mapErrorText = document.getElementById("mapErrorText");
  const mapRetry = document.getElementById("mapRetry");
  const mapUseOsm = document.getElementById("mapUseOsm");
  const mapKeyHint = document.getElementById("mapKeyHint");
  const mapProviderNote = document.getElementById("mapProviderNote");
  const kindFilter = document.getElementById("kindFilter");
  const showStaging = document.getElementById("showStaging");
  const disciplineFiltersEl = document.getElementById("disciplineFilters");
  const disciplineHint = document.getElementById("disciplineHint");
  const spotCard = document.getElementById("spotCard");
  const searchInput = document.getElementById("searchInput");
  const searchChips = document.getElementById("searchChips");
  const searchSuggest = document.getElementById("searchSuggest");
  const searchClear = document.getElementById("searchClear");
  const omniboxField = document.getElementById("omniboxField");
  const emptyReset = document.getElementById("emptyReset");
  const insightStats = document.getElementById("insightStats");
  const insightSelected = document.getElementById("insightSelected");
  const weatherStrip = document.getElementById("weatherStrip");
  const headerWeather = document.getElementById("headerWeather");
  const windLayerToggle = document.getElementById("windLayerToggle");
  const ownerAdminOpen = document.getElementById("ownerAdminOpen");
  const ownerAdminRoot = document.getElementById("ownerAdminRoot");
  const EMBED_MODE = document.body?.dataset?.mode === "embed";
  const EMBED_HOST = document.body?.dataset?.host || "mywave";
  const MAP_REGION = (
    document.body?.dataset?.region ||
    new URLSearchParams(location.search).get("region") ||
    ""
  )
    .trim()
    .toLowerCase();
  let regionMeta = null;

  function normalizeTelegramUrl(raw) {
    if (!raw) return null;
    const value = String(raw).trim();
    if (!value) return null;
    if (/^https?:\/\//i.test(value)) return value;
    if (value.startsWith("t.me/") || value.startsWith("telegram.me/")) {
      return `https://${value}`;
    }
    const handle = value.replace(/^@/, "");
    if (/^[A-Za-z0-9_]{4,}$/.test(handle)) return `https://t.me/${handle}`;
    return null;
  }

  function windDirLabel(deg) {
    if (deg == null || Number.isNaN(Number(deg))) return "—";
    const d = ((Number(deg) % 360) + 360) % 360;
    const names = ["С", "СВ", "В", "ЮВ", "Ю", "ЮЗ", "З", "СЗ"];
    return `${names[Math.round(d / 45) % 8]} ${Math.round(d)}°`;
  }

  function formatWeatherStrip(weather) {
    const air =
      weather && weather.status === "ok" && weather.air_c != null
        ? `${Math.round(weather.air_c)}°C`
        : "—";
    const windSpeed =
      weather && weather.status === "ok" && weather.wind_mps != null
        ? `${Number(weather.wind_mps).toFixed(1)} м/с`
        : "—";
    const windDir =
      weather && weather.status === "ok" ? windDirLabel(weather.direction_from_deg) : "—";
    const gust =
      weather && weather.status === "ok" && weather.gust_mps != null
        ? `${Number(weather.gust_mps).toFixed(1)} м/с`
        : "—";
    const water =
      weather && weather.water_status === "measured" && weather.water_c != null
        ? `${Math.round(weather.water_c)}°C`
        : "нет данных";
    const layer = weather?.wind_layer?.enabled
      ? weather.wind_layer.label || "Ветер — стрелки"
      : "Ветровой слой недоступен";
    // Attribution not shown in chrome/card (legal credit stays in footer provider-note).
    const html = `
      <span>Воздух <b>${escapeHtml(air)}</b></span>
      <span>Ветер <b>${escapeHtml(windSpeed)}</b> ${escapeHtml(windDir)}</span>
      <span>Порывы <b>${escapeHtml(gust)}</b></span>
      <span>Вода <b>${escapeHtml(water)}</b></span>
      <span class="weather-layer">${escapeHtml(layer)}</span>
    `;
    if (weatherStrip) weatherStrip.innerHTML = html;
    if (headerWeather) {
      headerWeather.innerHTML = `
        <span>Воздух <b>${escapeHtml(air)}</b></span>
        <span>Ветер <b>${escapeHtml(windSpeed)}</b> ${escapeHtml(windDir)}</span>
        <span>Вода <b>${escapeHtml(water)}</b></span>
      `;
    }
    if (windLayerToggle) {
      const can = Boolean(weather?.wind_layer?.enabled);
      windLayerToggle.disabled = !can;
      if (!can) {
        windLayerToggle.setAttribute("aria-pressed", "false");
        windLayerOn = false;
      }
    }
  }

  const RUSSIA_BOUNDS = [
    [41.2, 19.5],
    [81.9, 190.0],
  ];
  const RUSSIA_CENTER = [61.524, 105.318];
  const RUSSIA_ZOOM = 3;

  const FALLBACK_CATALOG = [
    { slug: "waterski_slalom", label: "Водные лыжи — слалом", short: "Слалом", symbol: "disc-waterski", color: "#7B5CFF", kind: "sport" },
    { slug: "waterski_tricks", label: "Водные лыжи — фигурное", short: "Фигурное", symbol: "disc-waterski", color: "#8B5CF6", kind: "sport" },
    { slug: "waterski_jump", label: "Водные лыжи — прыжки", short: "Прыжки", symbol: "disc-waterski", color: "#A78BFA", kind: "sport" },
    { slug: "adaptive_waterski", label: "Адаптивные водные лыжи", short: "Адаптив", symbol: "disc-waterski", color: "#6366F1", kind: "sport" },
    { slug: "wakesurf", label: "Вейксерф", short: "Вейксерф", symbol: "disc-wakesurf", color: "#14B8A6", kind: "sport" },
    { slug: "wakeskim", label: "Вейкским", short: "Вейкским", symbol: "disc-wakesurf", color: "#2DD4BF", kind: "sport" },
    { slug: "wakesurf_longboard", label: "Вейксерф-лонгборд", short: "Лонгборд", symbol: "disc-wakesurf", color: "#0D9488", kind: "sport" },
    { slug: "wakefoil", label: "Вейкфойл", short: "Вейкфойл", symbol: "disc-wakesurf", color: "#0F766E", kind: "sport" },
    { slug: "wakeboard_boat", label: "Вейкборд — катер", short: "Вейкборд", symbol: "disc-wakeboat", color: "#1D4ED8", kind: "sport" },
    { slug: "wakeskate", label: "Вейкскейт", short: "Вейкскейт", symbol: "disc-wakeboat", color: "#2563EB", kind: "sport" },
    { slug: "wakeboard_cable", label: "Вейкборд — электротяга", short: "Кабель-вейк", symbol: "disc-cable-ring", color: "#059669", kind: "sport" },
    { slug: "waterski_cable", label: "Водные лыжи — электротяга", short: "Лыжи-кабель", symbol: "disc-cable-ring", color: "#10B981", kind: "sport" },
    { slug: "cable_ring", label: "Кольцо — электротяга", short: "Кольцо", symbol: "disc-cable-ring", color: "#22C55E", kind: "installation" },
    { slug: "cable_reverse", label: "Реверс — электротяга", short: "Реверс", symbol: "disc-cable-reverse", color: "#EC4899", kind: "installation" },
    { slug: "cable_pool", label: "Бассейн — электротяга", short: "Бассейн", symbol: "disc-cable-pool", color: "#38BDF8", kind: "installation" },
  ];

  /** Inline glyph paths (white on colored tile) — matches /static/icons/disciplines.svg */
  const GLYPH_INNER = {
    "disc-waterski":
      '<path fill="currentColor" d="M30.2 9.4c1.4.2 2.4 1.5 2.2 2.9-.2 1.1-.9 1.9-1.9 2.2l-7.2 2.1 1.2 4.1 5.4-1.2c.7-.2 1.4.2 1.7.8l1.1 2.4c.3.7 0 1.5-.7 1.8l-6.8 2.9-1.5 5.2c-.2.8-1 1.3-1.8 1.1-.8-.2-1.3-1-1.1-1.8l1.3-4.6-3.4 1.1c-.9.3-1.9-.2-2.2-1.1L14.2 24c-.3-.9.2-1.9 1.1-2.2l4.9-1.6-1-3.4-5.1 1.5c-.9.3-1.9-.3-2.1-1.2l-.5-2.1c-.2-.9.4-1.8 1.3-2l8.6-2.5c.4-.1.8-.1 1.2 0l7.6 1.9z"/><path fill="currentColor" d="M10.5 34.2c6.2-1.4 14.8-.6 21.8 2.1 1 .4.9 1.8-.1 2.1-6.5 1.8-14.2 1.4-20.2-.2-1.1-.3-1.6-1.6-.7-2.4.3-.3.7-.5 1.2-.6z"/><path fill="currentColor" opacity=".85" d="M33.5 28.5c2.8 1.2 5.4 3.4 6.8 5.6.5.8-.3 1.8-1.2 1.4-2.2-1.1-4.6-2.8-6.4-4.7-.6-.6-.2-1.7.8-2.3z"/>',
    "disc-wakesurf":
      '<path fill="currentColor" d="M6 31.5c4.2-7.8 11.2-12.2 18.8-12.2 4.6 0 8.7 1.5 12.1 4.1 1.1.9.3 2.7-1.1 2.3-3.2-.9-6.5-1.3-9.7-.5-5.3 1.3-9.6 5.2-12.4 10.4-.5.9-1.8.7-2.2-.3-.4-.9-.3-2.1.5-3.8z"/><path fill="currentColor" d="M24.2 14.2c2.6-3.8 7.1-5.6 11.4-3.8 1.1.5 1 2.1-.2 2.4-3.2.8-5.8 2.4-7.4 5.1-.5.8-1.8.7-2.2-.2-.4-.8-.4-1.9-.6-3.5z"/><path fill="currentColor" opacity=".9" d="M8.5 35.8c7.4 2.8 16.6 3.1 24.2.6 1.1-.4 2.1.8 1.4 1.7-3.2 4-9.1 6.1-15.2 5.2-4.2-.6-8-2.8-10-5.7-.6-.9.3-2.1 1.4-1.7 2.6.9 5.4 1.4 8.2 1.4z"/>',
    "disc-wakeboat":
      '<path fill="currentColor" d="M9.5 29.2c1.8-4.2 6.2-7 11.2-7.4l8.8-.6c2.1-.1 4 .8 5.2 2.4l2.6 3.4c.5.7 0 1.7-.9 1.7H11.2c-1.2 0-2-.9-1.7-1.95z"/><path fill="currentColor" d="M14 21.8h3.2v6.2H14z"/><path fill="currentColor" d="M22.2 12.5c.5 0 .9.4.9.9v7.8h-2.2v-5.2l-3.4 1.1c-.5.2-1-.2-1-.7v-1.2c0-.4.2-.7.6-.9l4.1-1.5c.3-.1.7-.3 1-.3z"/><path fill="currentColor" d="M19.8 14.2h5.4c.4 0 .7.3.7.7v1.2c0 .4-.3.7-.7.7h-5.4c-.4 0-.7-.3-.7-.7v-1.2c0-.4.3-.7.7-.7z"/><path fill="currentColor" d="M8 32.8h31.2c1.1 0 1.7 1.3.9 2.1-.9.9-2.5 1.6-4.6 1.6H12.8c-2.4 0-4.2-.8-5.1-1.8-.7-.8-.1-1.9.9-1.9z"/><circle fill="currentColor" cx="16.2" cy="29.5" r="1.2"/><circle fill="currentColor" cx="28.8" cy="29.5" r="1.2"/>',
    "disc-cable-ring":
      '<path stroke="currentColor" stroke-width="2.2" stroke-linejoin="round" fill="none" d="M24 9.5 L35.5 17.5 L31.2 31.5 L16.8 31.5 L12.5 17.5 Z"/><circle fill="currentColor" cx="24" cy="9.5" r="2.6"/><circle fill="currentColor" cx="35.5" cy="17.5" r="2.6"/><circle fill="currentColor" cx="31.2" cy="31.5" r="2.6"/><circle fill="currentColor" cx="16.8" cy="31.5" r="2.6"/><circle fill="currentColor" cx="12.5" cy="17.5" r="2.6"/><path stroke="currentColor" stroke-width="1.4" d="M24 9.5v-3.2M35.5 17.5l2.6-2M31.2 31.5l1.8 2.6M16.8 31.5l-1.8 2.6M12.5 17.5l-2.6-2"/>',
    "disc-cable-reverse":
      '<path stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" fill="none" d="M10 34 L16 12 L22 34"/><path stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" fill="none" d="M26 34 L32 12 L38 34"/><path stroke="currentColor" stroke-width="2.4" stroke-linecap="round" d="M16 12 H32"/><path stroke="currentColor" stroke-width="1.6" d="M12 34h8M28 34h8"/><circle fill="currentColor" cx="16" cy="12" r="2.2"/><circle fill="currentColor" cx="32" cy="12" r="2.2"/>',
    "disc-cable-pool":
      '<path stroke="currentColor" stroke-width="2.2" stroke-linecap="round" fill="none" d="M16 10v14M24 10v14"/><path stroke="currentColor" stroke-width="2.2" stroke-linecap="round" d="M16 14h8M16 19h8"/><path stroke="currentColor" stroke-width="2.2" stroke-linecap="round" fill="none" d="M10 28c2.5 2.2 5.5 2.2 8 0s5.5-2.2 8 0 5.5 2.2 8 0"/><path stroke="currentColor" stroke-width="2.2" stroke-linecap="round" fill="none" d="M10 34c2.5 2.2 5.5 2.2 8 0s5.5-2.2 8 0 5.5 2.2 8 0"/>',
  };

  let selectedDisciplines = new Set();
  let disciplineCatalog = FALLBACK_CATALOG;
  let disciplineCounts = {};
  let filterAliases = {};
  let allFeatures = [];
  let mapMeta = {};
  let map = null;
  let placemarks = null;
  /** @type {"yandex"|"leaflet"|null} */
  let mapEngine = null;
  let leafletLayerGroup = null;
  let lastMapsApiKey = "";
  let pinLayout = null;
  let selectedPinId = null;
  let selectedClusterKey = null;
  let clusterLayout = null;
  let searchQuery = "";
  let suggestOpen = false;
  let suggestItems = [];
  let suggestIndex = -1;
  let windLayerOn = false;
  let windCollection = null;
  let windLoadTimer = null;
  let clubManageConfig = {
    moderator_telegram: "@MyWave23",
    moderator_email: "y.valeev@gmail.com",
  };
  let ownerAdmin = null;

  function listOwnerSpots() {
    const rows = [];
    const seen = new Set();
    allFeatures.forEach((f) => {
      const p = f.properties || {};
      if (p.pin_kind === "staging_approximate") return;
      const manageId = p.manage_spot_id || p.parent_spot_id || p.id;
      if (!manageId || seen.has(manageId)) return;
      seen.add(manageId);
      rows.push({
        id: p.id,
        manageSpotId: manageId,
        name: p.name || manageId,
      });
    });
    rows.sort((a, b) => a.name.localeCompare(b.name, "ru"));
    return rows;
  }

  function initOwnerAdminModule() {
    if (!ownerAdminRoot || EMBED_MODE) return null;
    return createOwnerAdmin({
      root: ownerAdminRoot,
      openButton: ownerAdminOpen,
      getSpots: listOwnerSpots,
      getConfig: () => clubManageConfig,
    });
  }

  function escapeHtml(value) {
    return String(value ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;");
  }

  function glyphSvg(symbol) {
    const inner = GLYPH_INNER[symbol] || GLYPH_INNER["disc-wakesurf"];
    return `<svg viewBox="0 0 48 48" aria-hidden="true">${inner}</svg>`;
  }

  function setStatus(text, ok) {
    // Success/idle: hide counters. Show pill only for errors / blocking states.
    const show = Boolean(text) && ok === false;
    statusPill.hidden = !show;
    statusPill.textContent = show ? text : "";
    statusPill.classList.toggle("ok", false);
    statusPill.classList.toggle("bad", show);
  }

  function renderStats(_meta) {
    if (!statsEl) return;
    statsEl.innerHTML = "";
    statsEl.hidden = true;
  }

  function expandedDisciplineFilter() {
    const out = new Set();
    selectedDisciplines.forEach((slug) => {
      out.add(slug);
      (filterAliases[slug] || []).forEach((alias) => out.add(alias));
    });
    return out;
  }

  function featureSearchBlob(f) {
    const p = f.properties || {};
    const discText = (p.disciplines || [])
      .map((slug) => {
        const meta = disciplineCatalog.find((d) => d.slug === slug);
        return [meta?.label, meta?.short, slug].filter(Boolean).join(" ");
      })
      .join(" ");
    return [p.name, p.address, p.discipline_label, discText, p.entity_type]
      .filter(Boolean)
      .join(" ")
      .toLowerCase();
  }

  function filteredFeatures() {
    let list = allFeatures;
    if (selectedDisciplines.size) {
      const wanted = expandedDisciplineFilter();
      list = list.filter((f) => {
        const tags = f.properties?.disciplines || [];
        return tags.some((t) => wanted.has(t));
      });
    }
    if (searchQuery) {
      const q = searchQuery.toLowerCase();
      list = list.filter((f) => featureSearchBlob(f).includes(q));
    }
    return list;
  }

  function updateDisciplineHint() {
    if (!disciplineHint) return;
    if (!selectedDisciplines.size) {
      disciplineHint.textContent = "Показаны все дисциплины";
      return;
    }
    const labels = disciplineCatalog
      .filter((d) => selectedDisciplines.has(d.slug))
      .map((d) => d.short || d.label);
    disciplineHint.textContent = `Фильтр: ${labels.join(" · ")}`;
  }

  function syncSearchChrome() {
    const hasFilters = selectedDisciplines.size > 0 || Boolean(searchQuery);
    if (searchClear) searchClear.hidden = !hasFilters;
    renderSearchChips();
    updateDisciplineHint();
  }

  function renderSearchChips() {
    if (!searchChips) return;
    const chips = [];
    selectedDisciplines.forEach((slug) => {
      const meta = disciplineCatalog.find((d) => d.slug === slug);
      const label = meta?.short || meta?.label || slug;
      const color = meta?.color || "#64748b";
      chips.push(
        `<span class="omnibox-chip" style="--disc-color:${color}">
          <span>${escapeHtml(label)}</span>
          <button type="button" data-remove-slug="${escapeHtml(slug)}" aria-label="Убрать ${escapeHtml(label)}">×</button>
        </span>`
      );
    });
    searchChips.innerHTML = chips.join("");
    searchChips.querySelectorAll("[data-remove-slug]").forEach((btn) => {
      btn.addEventListener("click", (ev) => {
        ev.preventDefault();
        ev.stopPropagation();
        selectedDisciplines.delete(btn.getAttribute("data-remove-slug"));
        applySearchState();
      });
    });
  }

  function setSuggestOpen(open) {
    suggestOpen = open;
    if (searchSuggest) searchSuggest.hidden = !open;
    if (omniboxField) omniboxField.classList.toggle("is-open", open);
    if (searchInput) searchInput.setAttribute("aria-expanded", open ? "true" : "false");
    if (!open) {
      suggestIndex = -1;
      suggestItems = [];
    }
  }

  function buildSuggestions(rawQuery) {
    const q = (rawQuery || "").trim().toLowerCase();
    const discHits = [];
    disciplineCatalog.forEach((item) => {
      const count = disciplineCounts[item.slug] ?? 0;
      const hay = `${item.label} ${item.short || ""} ${item.slug}`.toLowerCase();
      if (q && !hay.includes(q)) return;
      discHits.push({
        kind: "discipline",
        slug: item.slug,
        label: item.label,
        short: item.short || item.label,
        color: item.color,
        symbol: item.symbol,
        count,
        active: selectedDisciplines.has(item.slug),
      });
    });
    discHits.sort((a, b) => {
      if (a.active !== b.active) return a.active ? -1 : 1;
      if ((b.count || 0) !== (a.count || 0)) return (b.count || 0) - (a.count || 0);
      return a.label.localeCompare(b.label, "ru");
    });

    const placeHits = [];
    if (q.length >= 1) {
      allFeatures.forEach((f) => {
        if (!featureSearchBlob(f).includes(q)) return;
        const p = f.properties || {};
        placeHits.push({
          kind: "place",
          id: p.id,
          entityType: p.entity_type || "spot",
          label: p.name || "Спот",
          meta: p.address || p.discipline_label || "",
          color: p.discipline_color || "#64748b",
          symbol: p.discipline_symbol || "disc-wakesurf",
          feature: f,
        });
      });
      placeHits.sort((a, b) => a.label.localeCompare(b.label, "ru"));
    }

    return {
      disciplines: discHits.slice(0, q ? 8 : 12),
      places: placeHits.slice(0, 8),
    };
  }

  function renderSuggestions(rawQuery) {
    if (!searchSuggest) return;
    const packs = buildSuggestions(rawQuery);
    suggestItems = [];
    const blocks = [];
    if (packs.disciplines.length) {
      blocks.push(`<p class="omnibox-section">Дисциплины</p>`);
      packs.disciplines.forEach((item) => {
        const idx = suggestItems.length;
        suggestItems.push(item);
        blocks.push(
          `<button type="button" class="omnibox-item" role="option" data-suggest-index="${idx}" style="--disc-color:${item.color}">
            <span class="glyph">${glyphSvg(item.symbol)}</span>
            <span class="name"><b>${escapeHtml(item.label)}</b><small>${
              item.active ? "выбрано · снять" : "фильтр по дисциплине"
            }</small></span>
            <span class="count">${item.count}</span>
          </button>`
        );
      });
    }
    if (packs.places.length) {
      blocks.push(`<p class="omnibox-section">Споты и клубы</p>`);
      packs.places.forEach((item) => {
        const idx = suggestItems.length;
        suggestItems.push(item);
        blocks.push(
          `<button type="button" class="omnibox-item" role="option" data-suggest-index="${idx}" style="--disc-color:${item.color}">
            <span class="glyph">${glyphSvg(item.symbol)}</span>
            <span class="name"><b>${escapeHtml(item.label)}</b><small>${escapeHtml(
              item.meta || "Открыть паспорт"
            )}</small></span>
            <span class="count"></span>
          </button>`
        );
      });
    }
    if (!blocks.length) {
      searchSuggest.innerHTML = `<p class="omnibox-empty">Нет совпадений. Попробуйте другое название или дисциплину.</p>`;
      setSuggestOpen(true);
      return;
    }
    searchSuggest.innerHTML = blocks.join("");
    searchSuggest.querySelectorAll("[data-suggest-index]").forEach((btn) => {
      btn.addEventListener("mousedown", (ev) => {
        ev.preventDefault();
        const idx = Number(btn.getAttribute("data-suggest-index"));
        chooseSuggestion(idx);
      });
    });
    setSuggestOpen(true);
    highlightSuggestion(-1);
  }

  function highlightSuggestion(index) {
    suggestIndex = index;
    if (!searchSuggest) return;
    searchSuggest.querySelectorAll(".omnibox-item").forEach((el, i) => {
      el.classList.toggle("is-active", i === index);
    });
  }

  function chooseSuggestion(index) {
    const item = suggestItems[index];
    if (!item) return;
    if (item.kind === "discipline") {
      if (selectedDisciplines.has(item.slug)) selectedDisciplines.delete(item.slug);
      else selectedDisciplines.add(item.slug);
      if (searchInput) searchInput.value = "";
      searchQuery = "";
      applySearchState();
      renderSuggestions("");
      searchInput?.focus();
      return;
    }
    if (item.kind === "place") {
      if (searchInput) searchInput.value = item.label;
      searchQuery = item.label;
      setSuggestOpen(false);
      applySearchState();
      const props = item.feature?.properties;
      if (props) openSpotCard(props).catch(() => {});
      paintMap(false);
      if (map && item.feature?.geometry?.coordinates) {
        const [lng, lat] = item.feature.geometry.coordinates;
        focusMapAt(lat, lng, 12);
      }
    }
  }

  function applySearchState() {
    syncSearchChrome();
    paintMap(false);
    renderInsightPanel();
  }

  function clearSearchAndFilters() {
    selectedDisciplines.clear();
    searchQuery = "";
    if (searchInput) searchInput.value = "";
    setSuggestOpen(false);
    applySearchState();
  }

  function pluralRu(n, one, few, many) {
    const abs = Math.abs(n) % 100;
    const d = abs % 10;
    if (abs > 10 && abs < 20) return many;
    if (d === 1) return one;
    if (d >= 2 && d <= 4) return few;
    return many;
  }

  function renderInsightPanel() {
    const features = filteredFeatures();
    const verified = features.filter((f) => f.properties?.pin_kind !== "staging_approximate").length;
    const drafts = features.length - verified;
    if (insightStats) {
      if (!features.length) {
        insightStats.innerHTML = `<p class="insight-empty">На карте нет объектов под текущий фильтр или поиск. Снимите фильтр или измените запрос.</p>`;
      } else {
        const totalLabel = pluralRu(features.length, "объект", "объекта", "объектов");
        const draftNote = drafts
          ? ` · ${drafts} ${pluralRu(drafts, "черновик", "черновика", "черновиков")}`
          : "";
        const searchNote = searchQuery
          ? `<p class="meta">Поиск: «${escapeHtml(searchQuery)}»</p>`
          : "";
        insightStats.innerHTML = `
          <p class="insight-count"><b>${features.length}</b> ${totalLabel} на карте</p>
          <p class="meta">${verified} с проверенным GPS${draftNote}</p>
          ${searchNote}
        `;
      }
    }
    if (insightSelected) {
      const hit = selectedPinId
        ? allFeatures.find((f) => f.properties?.id === selectedPinId)
        : null;
      if (!hit) {
        insightSelected.hidden = true;
        insightSelected.innerHTML = "";
      } else {
        const p = hit.properties || {};
        const disc = (p.disciplines || [])
          .map((slug) => disciplineCatalog.find((d) => d.slug === slug)?.label || slug)
          .filter(Boolean)
          .slice(0, 3)
          .join(" · ");
        const kind =
          p.pin_kind === "staging_approximate" ? "Черновик на проверке" : "Проверенный паспорт";
        insightSelected.hidden = false;
        insightSelected.innerHTML = `
          <h2>Выбрано на карте</h2>
          <p class="insight-selected-name">${escapeHtml(p.name || "Спот")}</p>
          <p class="meta">${escapeHtml(kind)}${disc ? ` · ${escapeHtml(disc)}` : ""}</p>
          <p class="meta">Полный паспорт — в карточке справа на карте.</p>
        `;
      }
    }
  }

  function renderDisciplineFilters() {
    // Legacy sidebar list kept only as hidden hook; primary UX is the omnibox.
    syncSearchChrome();
    if (!disciplineFiltersEl) return;
    disciplineFiltersEl.innerHTML = "";
  }

  function sleep(ms) {
    return new Promise((resolve) => setTimeout(resolve, ms));
  }

  function hideMapOverlays() {
    if (emptyState) emptyState.hidden = true;
    if (mapError) mapError.hidden = true;
    if (mapKeyHint) mapKeyHint.hidden = true;
  }

  function showMapError(message) {
    if (emptyState) emptyState.hidden = true;
    if (mapKeyHint) mapKeyHint.hidden = true;
    if (mapErrorText && message) mapErrorText.textContent = message;
    if (mapError) mapError.hidden = false;
  }

  function loadScriptOnce(src, attrName) {
    return new Promise((resolve, reject) => {
      const existing = document.querySelector(`script[${attrName}]`);
      if (existing) {
        if (existing.dataset.loaded === "1") {
          resolve();
          return;
        }
        existing.addEventListener("load", () => resolve(), { once: true });
        existing.addEventListener("error", () => reject(new Error(`script failed: ${src}`)), {
          once: true,
        });
        return;
      }
      const script = document.createElement("script");
      script.src = src;
      script.async = true;
      script.setAttribute(attrName, "1");
      script.onload = () => {
        script.dataset.loaded = "1";
        resolve();
      };
      script.onerror = () => reject(new Error(`script failed: ${src}`));
      document.head.appendChild(script);
    });
  }

  function loadCssOnce(href, attrName) {
    if (document.querySelector(`link[${attrName}]`)) return;
    const link = document.createElement("link");
    link.rel = "stylesheet";
    link.href = href;
    link.setAttribute(attrName, "1");
    document.head.appendChild(link);
  }

  function loadYmapsScriptOnce(apiKey) {
    return new Promise((resolve, reject) => {
      if (window.ymaps) {
        window.ymaps.ready(() => resolve(window.ymaps));
        return;
      }
      const params = new URLSearchParams({ lang: "ru_RU" });
      if (apiKey) params.set("apikey", apiKey);
      const src = `https://api-maps.yandex.ru/2.1/?${params.toString()}`;
      const attr = "data-spotmap-ymaps";
      const existing = document.querySelector(`script[${attr}]`);
      if (existing) {
        existing.addEventListener(
          "load",
          () => {
            if (!window.ymaps) {
              reject(new Error("ymaps not available"));
              return;
            }
            window.ymaps.ready(() => resolve(window.ymaps));
          },
          { once: true }
        );
        existing.addEventListener(
          "error",
          () => reject(new Error("yandex maps script failed")),
          { once: true }
        );
        return;
      }
      const script = document.createElement("script");
      script.src = src;
      script.async = true;
      script.setAttribute(attr, "1");
      script.onload = () => {
        if (!window.ymaps) {
          reject(new Error("ymaps not available"));
          return;
        }
        window.ymaps.ready(() => resolve(window.ymaps));
      };
      script.onerror = () => reject(new Error("yandex maps script failed"));
      document.head.appendChild(script);
    });
  }

  async function loadYmapsScript(apiKey, { retries = 3 } = {}) {
    let lastErr = null;
    for (let attempt = 1; attempt <= retries; attempt += 1) {
      try {
        // Remove failed tag so retry creates a fresh request.
        if (attempt > 1) {
          document.querySelectorAll("script[data-spotmap-ymaps]").forEach((el) => el.remove());
          // stale global guard
          try {
            delete window.ymaps;
          } catch (_) {
            window.ymaps = undefined;
          }
        }
        return await loadYmapsScriptOnce(apiKey);
      } catch (err) {
        lastErr = err;
        await sleep(400 * attempt);
      }
    }
    throw lastErr || new Error("yandex maps script failed");
  }

  async function loadLeaflet() {
    loadCssOnce("https://unpkg.com/leaflet@1.9.4/dist/leaflet.css", "data-spotmap-leaflet-css");
    await loadScriptOnce(
      "https://unpkg.com/leaflet@1.9.4/dist/leaflet.js",
      "data-spotmap-leaflet-js"
    );
    if (!window.L) throw new Error("leaflet not available");
    return window.L;
  }

  async function refreshWindLayer() {
    if (mapEngine !== "yandex" || !map || !window.ymaps || !windLayerOn) {
      if (windCollection && mapEngine === "yandex") windCollection.removeAll();
      return;
    }
    const bounds = map.getBounds();
    if (!bounds || bounds.length < 2) return;
    const sw = bounds[0];
    const ne = bounds[1];
    const qs = new URLSearchParams({
      min_lat: String(sw[0]),
      min_lng: String(sw[1]),
      max_lat: String(ne[0]),
      max_lng: String(ne[1]),
      step: "0.4",
    });
    try {
      const res = await fetch(`/v1/weather/wind-grid?${qs.toString()}`);
      if (!res.ok) return;
      const data = await res.json();
      if (!windCollection) {
        windCollection = new window.ymaps.GeoObjectCollection();
        map.geoObjects.add(windCollection);
      }
      windCollection.removeAll();
      const WIND_ICON = 48;
      (data.points || []).forEach((p) => {
        const from = Number(p.direction_from_deg);
        const to = (from + 180) % 360;
        const speed = Number(p.wind_mps) || 0;
        const half = WIND_ICON / 2;
        const mark = new window.ymaps.Placemark(
          [p.lat, p.lng],
          {
            hintContent: `${speed.toFixed(1)} м/с · от ${Math.round(from)}°`,
          },
          {
            iconLayout: "default#image",
            iconImageHref:
              "data:image/svg+xml;charset=UTF-8," +
              encodeURIComponent(
                `<svg xmlns="http://www.w3.org/2000/svg" width="${WIND_ICON}" height="${WIND_ICON}" viewBox="0 0 48 48">
                  <g transform="rotate(${to} 24 24)">
                    <path d="M24 4 L32 30 L24 24 L16 30 Z" fill="#0b3d4a" opacity="0.92"/>
                    <circle cx="24" cy="24" r="3.5" fill="#2a9d8f"/>
                  </g>
                </svg>`
              ),
            iconImageSize: [WIND_ICON, WIND_ICON],
            iconImageOffset: [-half, -half],
            zIndex: 100,
          }
        );
        windCollection.add(mark);
      });
    } catch (_err) {
      /* keep map usable if wind grid fails */
    }
  }

  function scheduleWindRefresh() {
    clearTimeout(windLoadTimer);
    windLoadTimer = setTimeout(() => {
      refreshWindLayer().catch(() => {});
    }, 350);
  }

  function focusMapAt(lat, lng, minZoom = 12) {
    if (!map || lat == null || lng == null) return;
    if (mapEngine === "yandex") {
      map.setCenter([lat, lng], Math.max(map.getZoom(), minZoom), { duration: 250 });
      return;
    }
    if (mapEngine === "leaflet") {
      map.setView([lat, lng], Math.max(map.getZoom(), minZoom), { animate: true });
    }
  }

  function resetMapContainer() {
    try {
      if (mapEngine === "yandex" && map?.destroy) map.destroy();
    } catch (_) {
      /* ignore */
    }
    try {
      if (mapEngine === "leaflet" && map?.remove) map.remove();
    } catch (_) {
      /* ignore */
    }
    map = null;
    placemarks = null;
    windCollection = null;
    leafletLayerGroup = null;
    pinLayout = null;
    clusterLayout = null;
    mapEngine = null;
    const el = document.getElementById("map");
    if (el) el.innerHTML = "";
  }

  function createMap(ymaps) {
    resetMapContainer();
    mapEngine = "yandex";
    map = new ymaps.Map(
      "map",
      {
        center: RUSSIA_CENTER,
        zoom: RUSSIA_ZOOM,
        controls: ["zoomControl", "typeSelector"],
      },
      {
        restrictMapArea: RUSSIA_BOUNDS,
        minZoom: 3,
        maxZoom: 18,
      }
    );
    placemarks = new ymaps.GeoObjectCollection();
    map.geoObjects.add(placemarks);
    windCollection = new ymaps.GeoObjectCollection();
    map.geoObjects.add(windCollection);
    map.events.add("boundschange", scheduleWindRefresh);
    if (mapProviderNote) {
      mapProviderNote.textContent =
        "Картография: Яндекс · погода: MET Norway (CC BY 4.0)";
    }

    pinLayout = ymaps.templateLayoutFactory.createClass(
      `<div class="spot-pin {% if properties.isActive %}is-active{% endif %}" style="--disc-color: $[properties.disciplineColor]">
        <div class="pin-body"></div>
        <div class="pin-face"></div>
      </div>`,
      {
        build() {
          pinLayout.superclass.build.call(this);
          const root = this.getElement();
          if (!root) return;
          const el = root.querySelector(".spot-pin");
          const face = root.querySelector(".pin-face");
          const glyph = this.getData().properties.get("glyphHtml");
          if (face && glyph) face.innerHTML = glyph;
          if (!el) return;
          el.addEventListener("mouseenter", () => el.classList.add("is-hover"));
          el.addEventListener("mouseleave", () => el.classList.remove("is-hover"));
        },
      }
    );

    // CIAN-style count badge for several clubs at one coordinate.
    clusterLayout = ymaps.templateLayoutFactory.createClass(
      `<div class="spot-cluster {% if properties.isActive %}is-active{% endif %}">
        <span class="spot-cluster-count">$[properties.countLabel]</span>
      </div>`,
      {
        build() {
          clusterLayout.superclass.build.call(this);
          const el = this.getElement()?.querySelector(".spot-cluster");
          if (!el) return;
          el.addEventListener("mouseenter", () => el.classList.add("is-hover"));
          el.addEventListener("mouseleave", () => el.classList.remove("is-hover"));
        },
      }
    );
  }

  async function createMapLeaflet() {
    const L = await loadLeaflet();
    resetMapContainer();
    const el = document.getElementById("map");
    if (!el) throw new Error("map container missing");
    mapEngine = "leaflet";
    map = L.map(el, {
      center: RUSSIA_CENTER,
      zoom: RUSSIA_ZOOM,
      minZoom: 3,
      maxZoom: 18,
      worldCopyJump: true,
    });
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
      maxZoom: 18,
    }).addTo(map);
    leafletLayerGroup = L.layerGroup().addTo(map);
    placemarks = null;
    windCollection = null;
    if (mapProviderNote) {
      mapProviderNote.textContent =
        "Картография: OpenStreetMap (запасной режим) · погода: MET Norway (CC BY 4.0)";
    }
    if (windLayerToggle) {
      windLayerOn = false;
      windLayerToggle.setAttribute("aria-pressed", "false");
      windLayerToggle.title = "Слой ветра доступен только на Яндекс.Картах";
    }
  }

  function formatClusterCount(n) {
    if (n >= 9) return "9+";
    return String(n);
  }

  function closeSpotCard() {
    if (spotCard) spotCard.hidden = true;
    selectedPinId = null;
    selectedClusterKey = null;
    renderInsightPanel();
  }

  function partnerOverlayHtml(partnerMeta) {
    const contracts = partnerMeta?.contracts || [];
    if (!contracts.length) return "";
    const lines = contracts
      .slice(0, 3)
      .map((c) => {
        const label = c.partner_status_label_ru || c.partner_status || "—";
        const bind = c.is_binding ? "договор" : "ещё не договор";
        return `<li><strong>${escapeHtml(label)}</strong> · ${escapeHtml(bind)}</li>`;
      })
      .join("");
    return `<div class="partner-overlay" data-pin-kind-unchanged="true">
      <p class="partner-overlay__title">Партнёрство ФВЛС</p>
      <ul class="partner-overlay__list">${lines}</ul>
      <p class="meta partner-overlay__note">Статус партнёрства ≠ pin на карте</p>
    </div>`;
  }

  function eventLinkOverlayHtml(eventMeta) {
    const links = eventMeta?.links || [];
    if (!links.length) return "";
    const lines = links
      .slice(0, 3)
      .map((link) => {
        const dates =
          link.event_start && link.event_end
            ? `${link.event_start}–${link.event_end}`
            : link.event_start || "";
        return `<li><strong>${escapeHtml(link.event_code || "event")}</strong>${
          dates ? ` · ${escapeHtml(dates)}` : ""
        }</li>`;
      })
      .join("");
    return `<div class="event-link-overlay" data-l2="true">
      <p class="event-link-overlay__title">Связь с календарём ФВЛС</p>
      <ul class="event-link-overlay__list">${lines}</ul>
      <p class="meta event-link-overlay__note">SpotMap L2 linked · не договор партнёрства</p>
    </div>`;
  }

  function renderPlaceCard(base, detail, partnerMeta, eventMeta) {
    if (!spotCard) return;
    const disciplines = detail?.disciplines || base.disciplines || [];
    // Prefer install facets + primary sports; hide noisy co-located duplicates in UI chips.
    // Cable facets/sports first so boat tags never crowd a winch-only passport.
    const prefer = [
      "cable_ring",
      "cable_reverse",
      "cable_pool",
      "wakeboard_cable",
      "waterski_cable",
      "wakeskate",
      "wakesurf",
      "wakeboard_boat",
      "waterski_slalom",
    ];
    const shown = [];
    for (const slug of prefer) {
      if (disciplines.includes(slug)) shown.push(slug);
    }
    for (const slug of disciplines) {
      if (!shown.includes(slug) && shown.length < 4) shown.push(slug);
    }
    const tags = shown
      .map((slug) => {
        const meta = disciplineCatalog.find((d) => d.slug === slug);
        const color = meta?.color || "#64748b";
        const label = meta?.short || meta?.label || slug;
        return `<span class="chip-tag" style="--disc-color:${color}">${escapeHtml(label)}</span>`;
      })
      .join("");
    const address = detail?.address_text || detail?.locality || "";
    const routeUrl = detail?.route_url || null;
    const lead = detail?.lead_cta;
    const leadHtml = lead
      ? `<a class="cta-primary" href="${escapeHtml(lead.href)}" target="_blank" rel="noopener noreferrer">${escapeHtml(
          lead.label
        )}</a>`
      : "";
    const secondary = [];
    if (detail?.contacts?.website) {
      secondary.push(
        `<a class="cta-secondary" href="${escapeHtml(
          detail.contacts.website
        )}" target="_blank" rel="noopener noreferrer">Сайт</a>`
      );
    }
    if (detail?.contacts?.phone) {
      const tel = String(detail.contacts.phone).replace(/[^\d+]/g, "");
      secondary.push(
        `<a class="cta-secondary" href="tel:${escapeHtml(tel)}">${escapeHtml(detail.contacts.phone)}</a>`
      );
    }
    const socialIcons = [];
    const tgHref = normalizeTelegramUrl(detail?.contacts?.telegram_url);
    if (tgHref) {
      socialIcons.push(
        `<a class="social-icon social-icon--telegram" href="${escapeHtml(
          tgHref
        )}" target="_blank" rel="noopener noreferrer" title="Telegram" aria-label="Telegram-канал">
          <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" focusable="false">
            <path fill="currentColor" d="M11.944 0A12 12 0 0 0 0 12a12 12 0 0 0 12 12 12 12 0 0 0 12-12A12 12 0 0 0 12 0a12 12 0 0 0-.056 0zm4.962 7.224c.1-.002.321.023.465.14a.506.506 0 0 1 .171.325c.016.093.036.306.02.472-.18 1.898-.962 6.502-1.36 8.627-.168.9-.499 1.201-.82 1.23-.696.065-1.225-.46-1.9-.902-1.056-.693-1.653-1.124-2.678-1.8-1.185-.78-.417-1.21.258-1.91.177-.184 3.247-2.977 3.307-3.23.007-.032.014-.15-.056-.212s-.174-.041-.249-.024c-.106.024-1.793 1.14-5.061 3.345-.48.33-.913.49-1.302.48-.428-.008-1.252-.241-1.865-.44-.752-.245-1.349-.374-1.297-.789.027-.216.325-.437.893-.663 3.498-1.524 5.83-2.529 6.998-3.014 3.332-1.386 4.025-1.627 4.476-1.635z"/>
          </svg>
        </a>`
      );
    }
    const socialHtml = socialIcons.length
      ? `<div class="card-social">${socialIcons.join("")}</div>`
      : "";
    const draftNote =
      base.pin_kind === "staging_approximate"
        ? '<p class="meta">Черновик — координаты уточняются</p>'
        : "";
    const wx = detail?.weather;
    if (wx) formatWeatherStrip(wx);
    const wxHtml =
      wx && wx.status === "ok"
        ? `<div class="score-block">
        <p class="score-label">Погода</p>
        <p class="meta">Воздух ${escapeHtml(
          wx.air_c != null ? `${Math.round(wx.air_c)}°C` : "—"
        )} · Ветер ${escapeHtml(
          wx.wind_mps != null ? `${Number(wx.wind_mps).toFixed(1)} м/с` : "—"
        )} ${escapeHtml(windDirLabel(wx.direction_from_deg))} · Порывы ${escapeHtml(
          wx.gust_mps != null ? `${Number(wx.gust_mps).toFixed(1)} м/с` : "—"
        )}</p>
        <p class="meta">Вода: ${escapeHtml(
          wx.water_status === "measured" && wx.water_c != null
            ? `${Math.round(wx.water_c)}°C`
            : "нет данных"
        )}</p>
      </div>`
        : "";
    const routeHtml = routeUrl
      ? `<a class="card-route" href="${escapeHtml(routeUrl)}" target="_blank" rel="noopener noreferrer">Маршрут в Яндекс.Картах</a>`
      : "";
    const leadDisclaimer =
      lead?.kind === "booking_go"
        ? `<p class="meta">Переход на сайт клуба — не подтверждение записи</p>`
        : "";
    const manage = detail?.club_manage || {};
    const manageSpotId = manage.manage_spot_id || detail?.parent_spot_id || detail?.id || base.id;
    const ownerClaimHtml =
      !EMBED_MODE && ownerAdmin && base.pin_kind !== "staging_approximate"
        ? ownerAdmin.cardActionHtml({
            label: manage.cta_label || "Это мой спот",
            spotId: detail?.id || base.id,
            manageSpotId,
            spotName: detail?.name || base.name || "",
          })
        : "";
    const partnerHtml = partnerOverlayHtml(partnerMeta);
    const eventHtml = eventLinkOverlayHtml(eventMeta);
    spotCard.hidden = false;
    spotCard.innerHTML = `
      <button type="button" class="close" aria-label="Закрыть">×</button>
      <h3>${escapeHtml(detail?.name || base.name || "Спот")}</h3>
      <div class="card-head-meta">
        ${address ? `<p class="meta card-address">${escapeHtml(address)}</p>` : ""}
        ${routeHtml}
        ${socialHtml}
      </div>
      ${draftNote}
      ${eventHtml}
      ${partnerHtml}
      ${wxHtml}
      <div class="tags">${tags || ""}</div>
      <div class="cta-row">${leadHtml}${secondary.join("")}</div>
      ${leadDisclaimer}
      ${ownerClaimHtml}
    `;
    spotCard.querySelector(".close")?.addEventListener("click", () => {
      closeSpotCard();
      paintMap(false);
      renderInsightPanel();
    });
    ownerAdmin?.bindCard(spotCard);
    renderInsightPanel();
  }

  async function openSpotCard(p) {
    if (!spotCard) return;
    // Search/omnibox must mark selection; otherwise detail fetch is dropped.
    selectedPinId = p.id;
    selectedClusterKey = null;
    // Staging pins: local card only (not published passport).
    if (p.pin_kind === "staging_approximate") {
      renderPlaceCard(p, {
        name: p.name,
        disciplines: p.disciplines || [],
        spot_score: {
          status: "pending",
          label: "Появится позже",
          hint: "Спот ещё на проверке",
        },
        convenience: [],
        lead_cta: null,
      });
      return;
    }
    renderPlaceCard(p, {
      name: p.name,
      disciplines: p.disciplines || [],
      spot_score: {
        status: "pending",
        label: "Появится позже",
        hint: "Загрузка…",
      },
      convenience: [],
      lead_cta: null,
    });
    try {
      const et = encodeURIComponent(p.entity_type || "spot");
      const res = await fetch(`/v1/public/places/${encodeURIComponent(p.id)}?entity_type=${et}`);
      if (!res.ok) throw new Error(`place ${res.status}`);
      const detail = await res.json();
      let partnerMeta = null;
      let eventMeta = null;
      try {
        const q =
          (p.entity_type || "spot") === "cable_installation"
            ? `installation_id=${encodeURIComponent(p.id)}`
            : `spot_id=${encodeURIComponent(detail.parent_spot_id || p.id)}`;
        const pr = await fetch(`/v1/partners/by-entity?${q}`);
        if (pr.ok) partnerMeta = await pr.json();
      } catch (_partnerErr) {
        partnerMeta = null;
      }
      try {
        const spotForEvent = encodeURIComponent(detail.parent_spot_id || p.id);
        const er = await fetch(`/v1/public/event-spot-links?spot_id=${spotForEvent}`);
        if (er.ok) eventMeta = await er.json();
      } catch (_eventErr) {
        eventMeta = null;
      }
      if (selectedPinId !== p.id) return;
      renderPlaceCard(p, detail, partnerMeta, eventMeta);
    } catch (_err) {
      if (selectedPinId !== p.id) return;
      renderPlaceCard(p, {
        name: p.name,
        disciplines: p.disciplines || [],
        spot_score: {
          status: "pending",
          label: "Появится позже",
          hint: "Собираем отзывы и проверенные факты",
        },
        convenience: [],
        lead_cta: null,
      });
    }
  }

  function openClusterCard(items, key) {
    if (!spotCard) return;
    const props = items.map((it) => it.feature.properties || {});
    const list = props
      .map((p) => {
        const disc = (p.disciplines || [])
          .map((slug) => disciplineCatalog.find((d) => d.slug === slug)?.label || slug)
          .join(", ");
        return `<button type="button" class="cluster-item" data-id="${escapeHtml(p.id)}">
          <span class="cluster-item-name">${escapeHtml(p.name || "Spot")}</span>
          <span class="cluster-item-meta">${escapeHtml(disc || "")}</span>
        </button>`;
      })
      .join("");
    spotCard.hidden = false;
    spotCard.innerHTML = `
      <button type="button" class="close" aria-label="Закрыть">×</button>
      <h3>Несколько клубов здесь</h3>
      <p class="meta">Выберите карточку</p>
      <div class="cluster-list">${list}</div>
    `;
    spotCard.querySelector(".close")?.addEventListener("click", () => {
      closeSpotCard();
      paintMap(false);
    });
    spotCard.querySelectorAll(".cluster-item").forEach((btn) => {
      btn.addEventListener("click", () => {
        const id = btn.dataset.id;
        const hit = props.find((p) => p.id === id);
        if (!hit) return;
        selectedPinId = id;
        selectedClusterKey = key;
        openSpotCard(hit);
        paintMap(false);
      });
    });
  }

  function collectFeatureGroups(features) {
    const groups = new Map();
    features.forEach((feature) => {
      const coords = feature.geometry?.coordinates;
      if (!coords || coords.length < 2) return;
      const lng = Number(coords[0]);
      const lat = Number(coords[1]);
      if (!Number.isFinite(lat) || !Number.isFinite(lng)) return;
      // Same building / shared venue GPS → one badge with count (CIAN-style).
      const key = `${lat.toFixed(5)},${lng.toFixed(5)}`;
      if (!groups.has(key)) groups.set(key, []);
      groups.get(key).push({ feature, lat, lng });
    });
    return groups;
  }

  function paintMapYandex(groups, fitBounds) {
    if (!map || !placemarks || !window.ymaps) return;
    placemarks.removeAll();
    groups.forEach((items, key) => {
      const lat = items[0].lat;
      const lng = items[0].lng;
      const count = items.length;

      if (count > 1) {
        const names = items.map((it) => it.feature.properties?.name || "Spot").join(", ");
        const mark = new window.ymaps.Placemark(
          [lat, lng],
          {
            countLabel: formatClusterCount(count),
            isActive: selectedClusterKey === key,
            hintContent: `${count} клубов: ${names}`,
          },
          {
            iconLayout: clusterLayout,
            iconShape: {
              type: "Circle",
              coordinates: [0, 0],
              radius: count >= 9 ? 18 : 14,
            },
            hideIconOnBalloonOpen: false,
          }
        );
        mark.events.add("click", () => {
          selectedClusterKey = key;
          selectedPinId = null;
          openClusterCard(items, key);
          paintMap(false);
        });
        placemarks.add(mark);
        return;
      }

      const p = items[0].feature.properties || {};
      const symbol = p.discipline_symbol || "disc-wakesurf";
      const color = p.discipline_color || "#64748b";
      const mark = new window.ymaps.Placemark(
        [lat, lng],
        {
          id: p.id,
          name: p.name || "Spot",
          disciplineColor: color,
          glyphHtml: glyphSvg(symbol),
          isActive: selectedPinId === p.id,
          hintContent: p.name || "Spot",
        },
        {
          iconLayout: pinLayout,
          iconShape: {
            type: "Circle",
            coordinates: [0, -22],
            radius: 18,
          },
          hideIconOnBalloonOpen: false,
        }
      );
      mark.events.add("click", () => {
        selectedPinId = p.id;
        selectedClusterKey = null;
        openSpotCard(p);
        paintMap(false);
      });
      placemarks.add(mark);
    });

    if (fitBounds) {
      const regionBounds = regionViewportBounds();
      if (regionBounds) {
        map.setBounds(regionBounds, { checkZoomRange: true, zoomMargin: 24 });
      } else {
        const bounds = placemarks.getBounds();
        if (bounds) map.setBounds(bounds, { checkZoomRange: true, zoomMargin: 48 });
      }
    }
  }

  function paintMapLeaflet(groups, fitBounds) {
    if (!map || !leafletLayerGroup || !window.L) return;
    const L = window.L;
    leafletLayerGroup.clearLayers();
    const latLngs = [];

    groups.forEach((items, key) => {
      const lat = items[0].lat;
      const lng = items[0].lng;
      const count = items.length;
      latLngs.push([lat, lng]);

      if (count > 1) {
        const names = items.map((it) => it.feature.properties?.name || "Spot").join(", ");
        const active = selectedClusterKey === key ? " is-active" : "";
        const icon = L.divIcon({
          className: "leaflet-cluster-pin",
          html: `<div class="spot-cluster${active}"><span class="spot-cluster-count">${escapeHtml(
            formatClusterCount(count)
          )}</span></div>`,
          iconSize: [0, 0],
          iconAnchor: [0, 0],
        });
        const mark = L.marker([lat, lng], { icon, title: `${count} клубов: ${names}` });
        mark.on("click", () => {
          selectedClusterKey = key;
          selectedPinId = null;
          openClusterCard(items, key);
          paintMap(false);
        });
        leafletLayerGroup.addLayer(mark);
        return;
      }

      const p = items[0].feature.properties || {};
      const symbol = p.discipline_symbol || "disc-wakesurf";
      const color = p.discipline_color || "#64748b";
      const active = selectedPinId === p.id ? " is-active" : "";
      const icon = L.divIcon({
        className: "leaflet-spot-pin",
        html: `<div class="spot-pin${active}" style="--disc-color:${escapeHtml(color)}">
          <div class="pin-body"></div>
          <div class="pin-face">${glyphSvg(symbol)}</div>
        </div>`,
        iconSize: [0, 0],
        iconAnchor: [0, 0],
      });
      const mark = L.marker([lat, lng], { icon, title: p.name || "Spot" });
      mark.on("click", () => {
        selectedPinId = p.id;
        selectedClusterKey = null;
        openSpotCard(p);
        paintMap(false);
      });
      leafletLayerGroup.addLayer(mark);
    });

    if (fitBounds) {
      const regionBounds = regionViewportBounds();
      if (regionBounds) {
        map.fitBounds(regionBounds, { padding: [24, 24], maxZoom: 11 });
      } else if (latLngs.length) {
        map.fitBounds(latLngs, { padding: [48, 48], maxZoom: 12 });
      }
    }
  }

  function paintMap(fitBounds) {
    if (!map || !mapEngine) return;
    const features = filteredFeatures();
    if (emptyState) emptyState.hidden = features.length > 0;
    if (mapError) mapError.hidden = true;

    renderStats({
      ...mapMeta,
      feature_count: features.length,
    });

    if (!features.length) {
      if (mapEngine === "yandex" && placemarks) placemarks.removeAll();
      if (mapEngine === "leaflet" && leafletLayerGroup) leafletLayerGroup.clearLayers();
      setStatus("", true);
      return;
    }

    const groups = collectFeatureGroups(features);
    if (mapEngine === "yandex") paintMapYandex(groups, fitBounds);
    else if (mapEngine === "leaflet") paintMapLeaflet(groups, fitBounds);

    renderInsightPanel();
    setStatus("", true);
  }

  function regionViewportBounds() {
    const vb = regionMeta?.viewport_bbox;
    if (!vb) return null;
    return [
      [vb.min_lat, vb.min_lng],
      [vb.max_lat, vb.max_lng],
    ];
  }

  function applyRegionMapLimits() {
    const bounds = regionViewportBounds();
    if (!map || !bounds) return;
    if (mapEngine === "yandex" && map.options) {
      map.options.set("restrictMapArea", bounds);
      map.options.set("minZoom", 8);
      map.setBounds(bounds, { checkZoomRange: true, zoomMargin: 24 });
    } else if (mapEngine === "leaflet" && window.L) {
      const L = window.L;
      const llb = L.latLngBounds(bounds);
      map.setMaxBounds(llb.pad(0.05));
      map.setMinZoom(8);
      map.fitBounds(llb, { padding: [24, 24], maxZoom: 11 });
    }
  }

  async function loadMapData() {
    if (!map || !mapEngine) return;
    const qs = new URLSearchParams();
    qs.set(
      "include_staging",
      !EMBED_MODE && showStaging?.checked ? "true" : "false"
    );
    if (MAP_REGION) qs.set("region", MAP_REGION);
    const res = await fetch(`/v1/map/points?${qs.toString()}`);
    if (!res.ok) throw new Error(`map ${res.status}`);
    const data = await res.json();
    allFeatures = data.features || [];
    mapMeta = data.meta || {};
    regionMeta = mapMeta.region || null;
    if (Array.isArray(mapMeta.discipline_catalog) && mapMeta.discipline_catalog.length) {
      disciplineCatalog = mapMeta.discipline_catalog;
    }
    disciplineCounts = mapMeta.discipline_counts || {};
    filterAliases = mapMeta.filter_aliases || {};
    renderDisciplineFilters();
    if (regionMeta?.restrict_pan) applyRegionMapLimits();
    paintMap(!regionMeta);
    if (regionMeta?.restrict_pan) applyRegionMapLimits();
    ownerAdmin?.refreshSpots();
  }

  async function loadQueue() {
    const kind = kindFilter.value;
    const qs = new URLSearchParams({ limit: "80" });
    if (kind) qs.set("kind", kind);
    const res = await fetch(`/v1/staging/candidates?${qs.toString()}`);
    if (!res.ok) throw new Error(`queue ${res.status}`);
    const data = await res.json();
    queueEl.innerHTML = (data.items || [])
      .map((item) => {
        const region = item.raw_region ? escapeHtml(item.raw_region) : "";
        const src = item.source_url
          ? `<a href="${escapeHtml(item.source_url)}" target="_blank" rel="noopener noreferrer">сайт</a>`
          : "";
        const onMap = item.has_approx_point
          ? '<span class="tag tag-ok">на карте</span>'
          : '<span class="tag tag-warn">нужен GPS</span>';
        const metaParts = [region, src].filter(Boolean).join(" · ");
        return `<li>
          <p class="name">${escapeHtml(item.raw_name)}</p>
          ${metaParts ? `<p class="meta">${metaParts}</p>` : ""}
          ${onMap}
        </li>`;
      })
      .join("");
    if (!data.items?.length) {
      queueEl.innerHTML = `<li><p class="meta">Пока пусто</p></li>`;
    }
  }

  if (!EMBED_MODE) {
    kindFilter?.addEventListener("change", () => {
      loadQueue().catch((err) => setStatus(`ошибка очереди: ${err.message}`, false));
    });
  }
  showStaging?.addEventListener("change", () => {
    loadMapData().catch((err) => setStatus(`ошибка карты: ${err.message}`, false));
  });
  windLayerToggle?.addEventListener("click", () => {
    if (windLayerToggle.disabled) return;
    windLayerOn = !windLayerOn;
    windLayerToggle.setAttribute("aria-pressed", windLayerOn ? "true" : "false");
    if (!windLayerOn && windCollection) windCollection.removeAll();
    else scheduleWindRefresh();
  });
  let searchTimer = null;
  searchInput?.addEventListener("input", () => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => {
      searchQuery = (searchInput.value || "").trim();
      applySearchState();
      renderSuggestions(searchInput.value || "");
    }, 140);
  });
  searchInput?.addEventListener("focus", () => {
    renderSuggestions(searchInput.value || "");
  });
  searchInput?.addEventListener("keydown", (ev) => {
    if (ev.key === "Escape") {
      setSuggestOpen(false);
      return;
    }
    if (!suggestOpen || !suggestItems.length) {
      if (ev.key === "Enter") {
        searchQuery = (searchInput.value || "").trim();
        applySearchState();
      }
      return;
    }
    if (ev.key === "ArrowDown") {
      ev.preventDefault();
      highlightSuggestion((suggestIndex + 1) % suggestItems.length);
    } else if (ev.key === "ArrowUp") {
      ev.preventDefault();
      highlightSuggestion((suggestIndex - 1 + suggestItems.length) % suggestItems.length);
    } else if (ev.key === "Enter") {
      ev.preventDefault();
      if (suggestIndex >= 0) chooseSuggestion(suggestIndex);
      else {
        searchQuery = (searchInput.value || "").trim();
        setSuggestOpen(false);
        applySearchState();
      }
    }
  });
  searchClear?.addEventListener("click", () => clearSearchAndFilters());
  emptyReset?.addEventListener("click", () => clearSearchAndFilters());
  document.addEventListener("click", (ev) => {
    const box = document.getElementById("omnibox");
    if (box && !box.contains(ev.target)) setSuggestOpen(false);
  });

  if (EMBED_MODE) {
    document.body.classList.add(`host-${EMBED_HOST}`);
    document.querySelector(".panel-block:last-of-type")?.setAttribute("hidden", "");
    const stagingToggle = document.querySelector("label.toggle");
    if (stagingToggle) stagingToggle.hidden = true;
    if (showStaging) showStaging.checked = false;
    if (ownerAdminOpen) ownerAdminOpen.hidden = true;
  } else {
    ownerAdmin = initOwnerAdminModule();
  }

  async function afterMapReady() {
    // Map pins are critical; weather/queue must never surface as "карта не загрузилась".
    await loadMapData();
    fetch("/v1/weather/point?lat=55.75&lon=37.62")
      .then((r) => r.json())
      .then((wx) => formatWeatherStrip(wx))
      .catch(() => {});
    if (!EMBED_MODE) {
      loadQueue().catch((err) =>
        setStatus(`очередь модерации: ${err.message}`, false)
      );
    }
  }

  async function bootYandexMap(apiKey) {
    const ymaps = await loadYmapsScript(apiKey);
    createMap(ymaps);
    hideMapOverlays();
    await afterMapReady();
  }

  async function bootOsmFallback(reason) {
    await createMapLeaflet();
    hideMapOverlays();
    setStatus(
      reason
        ? `Яндекс.Карты недоступны (${reason}) — OSM`
        : "Запасная карта OpenStreetMap",
      false
    );
    await afterMapReady();
  }

  async function bootMapApp() {
    renderDisciplineFilters();
    const [health, config] = await Promise.all([
      fetch("/health").then((r) => r.json()),
      fetch("/v1/config/public").then((r) => r.json()),
    ]);
    if (health.database !== "up") setStatus("БД недоступна", false);
    if (config.club_manage) {
      clubManageConfig = { ...clubManageConfig, ...config.club_manage };
    }
    if (config.weather?.wind_layer) {
      formatWeatherStrip({
        status: "unavailable",
        wind_layer: config.weather.wind_layer,
        water_status: "no_measurement",
      });
    }

    lastMapsApiKey = (config.yandex_maps_api_key || "").trim();
    if (!lastMapsApiKey) {
      if (mapKeyHint) mapKeyHint.hidden = false;
      if (emptyState) emptyState.hidden = true;
      setStatus("нужен YANDEX_MAPS_API_KEY — можно OSM", false);
      // Dev without key: still show spots on OSM.
      try {
        await bootOsmFallback("нет ключа Яндекс");
      } catch (osmErr) {
        showMapError(
          `Нет ключа Яндекс.Карт, OSM тоже не поднялся: ${osmErr.message}`
        );
      }
      if (!EMBED_MODE) await loadQueue().catch(() => {});
      return;
    }

    if (mapKeyHint) mapKeyHint.hidden = true;
    try {
      await bootYandexMap(lastMapsApiKey);
    } catch (err) {
      setStatus(`не удалось загрузить: ${err.message}`, false);
      showMapError(
        `Яндекс.Карты не загрузились (${err.message}). Повторите попытку или откройте запасную карту OSM — пины спотов останутся.`
      );
    }
  }

  mapRetry?.addEventListener("click", () => {
    hideMapOverlays();
    setStatus("повторная загрузка Яндекс.Карт…", false);
    bootYandexMap(lastMapsApiKey)
      .then(() => setStatus("", true))
      .catch((err) => {
        setStatus(`не удалось загрузить: ${err.message}`, false);
        showMapError(
          `Повтор не помог (${err.message}). Проверьте сеть / HTTP-рефереры ключа Яндекс или откройте OSM.`
        );
      });
  });
  mapUseOsm?.addEventListener("click", () => {
    hideMapOverlays();
    bootOsmFallback("ручной выбор")
      .then(() => {})
      .catch((err) => {
        setStatus(`OSM не загрузился: ${err.message}`, false);
        showMapError(`Запасная карта OSM тоже не поднялась: ${err.message}`);
      });
  });

  bootMapApp().catch((err) => {
    setStatus(`не удалось загрузить: ${err.message}`, false);
    showMapError(`Старт карты сорвался: ${err.message}`);
  });
