(() => {
  const ACRES_TO_HECTARES = 0.404686;
  const TOKEN_KEY = "smartcrop_token";
  const USER_KEY = "smartcrop_user";
  const DEMO_EMAIL = "demo.farmer@smartcrop.local";
  const DEMO_PASSWORD = "DemoFarmer2026!";
  const DEMO_NAME = "Demo Farmer";

  const state = {
    token: localStorage.getItem(TOKEN_KEY) || null,
    user: JSON.parse(localStorage.getItem(USER_KEY) || "null"),
    cropsData: null,
    locationsData: null,
    history: [],
    authMode: "login",
  };

  // DOM References
  const el = {
    healthBadge: document.getElementById("healthBadge"),
    healthText: document.getElementById("healthText"),
    authControls: document.getElementById("authControls"),
    globalAlert: document.getElementById("globalAlert"),
    modelNameLabel: document.getElementById("modelNameLabel"),

    form: document.getElementById("predictionForm"),
    cropSelect: document.getElementById("cropSelect"),
    seasonSelect: document.getElementById("seasonSelect"),
    stateSelect: document.getElementById("stateSelect"),
    districtSelect: document.getElementById("districtSelect"),
    rainfallInput: document.getElementById("rainfallInput"),
    histRainBadge: document.getElementById("histRainBadge"),
    yearInput: document.getElementById("yearInput"),
    yearHelp: document.getElementById("yearHelp"),
    areaInput: document.getElementById("areaInput"),
    areaUnitSelect: document.getElementById("areaUnitSelect"),
    areaConvertedText: document.getElementById("areaConvertedText"),
    formError: document.getElementById("formError"),
    predictBtn: document.getElementById("predictBtn"),
    predictSpinner: document.getElementById("predictSpinner"),
    predictBtnText: document.getElementById("predictBtnText"),

    resultPlaceholder: document.getElementById("resultPlaceholder"),
    resultContent: document.getElementById("resultContent"),
    priorityMediansGrid: document.getElementById("priorityMediansGrid"),
    resCropBadge: document.getElementById("resCropBadge"),
    resLocationText: document.getElementById("resLocationText"),
    resYieldValue: document.getElementById("resYieldValue"),
    resProductionValue: document.getElementById("resProductionValue"),
    resAreaInput: document.getElementById("resAreaInput"),
    resAreaHectares: document.getElementById("resAreaHectares"),
    resFormula: document.getElementById("resFormula"),
    resRainfall: document.getElementById("resRainfall"),
    resModelName: document.getElementById("resModelName"),
    resDate: document.getElementById("resDate"),
    benchmarkBars: document.getElementById("benchmarkBars"),
    resAdvisories: document.getElementById("resAdvisories"),

    historySearch: document.getElementById("historySearch"),
    refreshHistoryBtn: document.getElementById("refreshHistoryBtn"),
    historyEmpty: document.getElementById("historyEmpty"),
    historyTableWrap: document.getElementById("historyTableWrap"),
    historyBody: document.getElementById("historyBody"),

    authModal: document.getElementById("authModal"),
    authBackdrop: document.getElementById("authBackdrop"),
    closeAuthBtn: document.getElementById("closeAuthBtn"),
    tabLogin: document.getElementById("tabLogin"),
    tabRegister: document.getElementById("tabRegister"),
    authForm: document.getElementById("authForm"),
    nameGroup: document.getElementById("nameGroup"),
    authName: document.getElementById("authName"),
    authEmail: document.getElementById("authEmail"),
    authPassword: document.getElementById("authPassword"),
    authError: document.getElementById("authError"),
    authSubmitBtn: document.getElementById("authSubmitBtn"),
    authSpinner: document.getElementById("authSpinner"),
    authSubmitText: document.getElementById("authSubmitText"),
    demoLoginBtn: document.getElementById("demoLoginBtn"),
  };

  function showGlobalAlert(message, type = "info") {
    el.globalAlert.textContent = message;
    el.globalAlert.className = `alert alert-${type}`;
  }

  function hideGlobalAlert() {
    el.globalAlert.className = "alert hidden";
    el.globalAlert.textContent = "";
  }

  function setFormError(msg) {
    if (!msg) {
      el.formError.classList.add("hidden");
      el.formError.textContent = "";
    } else {
      el.formError.textContent = msg;
      el.formError.classList.remove("hidden");
    }
  }

  async function apiFetch(url, options = {}) {
    const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
    if (state.token && options.auth) {
      headers.Authorization = `Bearer ${state.token}`;
    }

    let response;
    try {
      response = await fetch(url, { ...options, headers });
    } catch (networkErr) {
      throw new Error("Unable to reach the Flask backend. Ensure the server is running.");
    }

    let data = {};
    try {
      data = await response.json();
    } catch (_) {
      throw new Error(`Unexpected response from server (HTTP ${response.status}).`);
    }

    if (!response.ok) {
      if (response.status === 401 && options.auth) {
        clearSession();
      }
      const err = new Error(data.error || `Request failed (HTTP ${response.status}).`);
      err.status = response.status;
      throw err;
    }
    return data;
  }

  function saveSession(token, user) {
    state.token = token;
    state.user = user;
    localStorage.setItem(TOKEN_KEY, token);
    localStorage.setItem(USER_KEY, JSON.stringify(user));
    renderAuthControls();
  }

  function clearSession() {
    state.token = null;
    state.user = null;
    state.history = [];
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
    renderAuthControls();
    renderHistory();
  }

  function renderAuthControls() {
    if (state.token && state.user) {
      el.authControls.innerHTML = `
        <span class="user-pill">👤 ${escapeHtml(state.user.name)}</span>
        <button id="logoutBtn" type="button" class="btn btn-outline btn-sm">Logout</button>
      `;
      document.getElementById("logoutBtn").addEventListener("click", () => {
        clearSession();
        showGlobalAlert("Logged out.", "info");
      });
    } else {
      el.authControls.innerHTML = `
        <button id="openAuthBtn" type="button" class="btn btn-outline btn-sm">Sign In / Register</button>
      `;
      document.getElementById("openAuthBtn").addEventListener("click", () => openAuthModal("login"));
    }
  }

  function openAuthModal(mode = "login") {
    state.authMode = mode;
    el.authError.classList.add("hidden");
    el.tabLogin.classList.toggle("active", mode === "login");
    el.tabRegister.classList.toggle("active", mode === "register");
    el.nameGroup.classList.toggle("hidden", mode === "login");
    el.authSubmitText.textContent = mode === "login" ? "Login" : "Register & Continue";
    el.authModal.classList.remove("hidden");
  }

  function closeAuthModal() {
    el.authModal.classList.add("hidden");
  }

  async function ensureAuthenticatedSession() {
    if (state.token) {
      try {
        const prof = await apiFetch("/api/profile", { auth: true });
        state.user = prof.user;
        localStorage.setItem(USER_KEY, JSON.stringify(prof.user));
        renderAuthControls();
        return;
      } catch (_) {
        clearSession();
      }
    }

    // Automatically sign in or register the Demo Farmer account via existing Flask auth endpoints
    try {
      const loginRes = await apiFetch("/api/login", {
        method: "POST",
        body: JSON.stringify({ email: DEMO_EMAIL, password: DEMO_PASSWORD }),
      });
      saveSession(loginRes.token, loginRes.user);
      showGlobalAlert("Signed in automatically as Demo Farmer (you can switch accounts anytime via Sign In / Register).", "info");
    } catch (_) {
      const regRes = await apiFetch("/api/register", {
        method: "POST",
        body: JSON.stringify({ name: DEMO_NAME, email: DEMO_EMAIL, password: DEMO_PASSWORD }),
      });
      saveSession(regRes.token, regRes.user);
      showGlobalAlert("Created Demo Farmer session so predictions are saved to SQLite history.", "info");
    }
  }

  async function checkHealth() {
    try {
      const data = await apiFetch("/api/health");
      el.healthBadge.className = "status-pill status-ok";
      el.healthText.textContent = `Ready • ${data.model_name || "Random Forest"}`;
      if (data.model_name) {
        el.modelNameLabel.textContent = data.model_name;
      }
    } catch (err) {
      el.healthBadge.className = "status-pill status-err";
      el.healthText.textContent = "Backend Offline";
      showGlobalAlert(err.message, "error");
    }
  }

  async function loadReferenceData() {
    try {
      const [cropsData, locationsData] = await Promise.all([
        apiFetch("/api/crops"),
        apiFetch("/api/locations"),
      ]);
      state.cropsData = cropsData;
      state.locationsData = locationsData;

      populateSelect(el.cropSelect, cropsData.crops, cropsData.crops.includes("Ragi") ? "Ragi" : cropsData.crops[0]);
      populateSelect(el.stateSelect, locationsData.states, locationsData.states.includes("Karnataka") ? "Karnataka" : locationsData.states[0]);

      updateSeasonsForCrop();
      updateDistrictsForState();
      updateHistoricalRainfall();

      if (cropsData.year_range) {
        el.yearInput.value = cropsData.default_year || cropsData.year_range.max;
        el.yearHelp.textContent = `Trained on ${cropsData.year_range.min}–${cropsData.year_range.max} records (default: ${cropsData.default_year}).`;
      }

      el.cropSelect.disabled = false;
      el.seasonSelect.disabled = false;
      el.stateSelect.disabled = false;
      el.districtSelect.disabled = false;
      el.predictBtn.disabled = false;

      renderPriorityMedians();
      updateConvertedAreaHint();
    } catch (err) {
      showGlobalAlert(`Failed to load crops and locations: ${err.message}`, "error");
    }
  }

  function populateSelect(selectEl, items, preferredValue) {
    selectEl.innerHTML = "";
    items.forEach((item) => {
      const opt = document.createElement("option");
      opt.value = item;
      opt.textContent = item;
      if (item === preferredValue) opt.selected = true;
      selectEl.appendChild(opt);
    });
  }

  function updateSeasonsForCrop() {
    if (!state.cropsData) return;
    const crop = el.cropSelect.value;
    const seasons = state.cropsData.seasons_by_crop[crop] || state.cropsData.seasons || [];
    const current = el.seasonSelect.value;
    const preferred = seasons.includes(current)
      ? current
      : (seasons.includes("Kharif") ? "Kharif" : seasons[0]);
    populateSelect(el.seasonSelect, seasons, preferred);
  }

  function updateDistrictsForState() {
    if (!state.locationsData) return;
    const st = el.stateSelect.value;
    const districts = state.locationsData.districts_by_state[st] || [];
    const preferred = districts.includes("BENGALURU RURAL") ? "BENGALURU RURAL" : districts[0];
    populateSelect(el.districtSelect, districts, preferred);
  }

  function updateHistoricalRainfall() {
    if (!state.locationsData) return;
    const st = el.stateSelect.value;
    const dist = el.districtSelect.value;
    const season = el.seasonSelect.value;

    const distVal = state.locationsData.rainfall_lookup?.[st]?.[dist]?.[season];
    const stateVal = state.locationsData.state_rainfall_lookup?.[st]?.[season];
    const rain = distVal ?? stateVal;

    if (rain !== undefined && rain !== null) {
      el.rainfallInput.value = Number(rain).toFixed(1);
      el.histRainBadge.textContent = `Hist. Median: ${Number(rain).toFixed(0)} mm`;
      el.histRainBadge.classList.remove("hidden");
    } else {
      el.histRainBadge.classList.add("hidden");
    }
  }

  function updateConvertedAreaHint() {
    const val = parseFloat(el.areaInput.value);
    const unit = el.areaUnitSelect.value;
    if (!Number.isFinite(val) || val <= 0) {
      el.areaConvertedText.textContent = "Enter a positive area value.";
      return;
    }
    const ha = unit === "acres" ? val * ACRES_TO_HECTARES : val;
    el.areaConvertedText.textContent =
      unit === "acres"
        ? `Converted area: ${ha.toFixed(4)} hectares`
        : `Area in hectares: ${ha.toFixed(4)} ha`;
  }

  function renderPriorityMedians() {
    if (!state.cropsData) return;
    const priority = (state.cropsData.priority_crops || []).slice(0, 6);
    const kaMedians = state.cropsData.karnataka_crop_median_yield || {};
    const inMedians = state.cropsData.crop_median_yield || {};

    el.priorityMediansGrid.innerHTML = priority
      .map((crop) => {
        const val = kaMedians[crop] ?? inMedians[crop];
        const display = val !== undefined ? `${Number(val).toFixed(2)} t/ha` : "--";
        return `
          <div class="median-chip">
            <span class="crop-name">${escapeHtml(crop)}</span>
            <span class="crop-val">${display}</span>
          </div>
        `;
      })
      .join("");
  }

  function renderPredictionResult(res) {
    el.resultPlaceholder.classList.add("hidden");
    el.resultContent.classList.remove("hidden");

    const loc = res.location || `${res.district}, ${res.state}`;
    el.resCropBadge.textContent = `${res.crop} • ${res.season}`;
    el.resLocationText.textContent = loc;
    el.resYieldValue.textContent = Number(res.predicted_yield).toFixed(2);
    el.resProductionValue.textContent = Number(res.expected_production).toFixed(2);

    el.resAreaInput.textContent = `${Number(res.area_input).toFixed(2)} ${res.area_unit}`;
    el.resAreaHectares.textContent = `${Number(res.area_hectares).toFixed(4)} ha`;
    el.resFormula.textContent = `${Number(res.predicted_yield).toFixed(2)} × ${Number(res.area_hectares).toFixed(2)} = ${Number(res.expected_production).toFixed(2)} t`;
    el.resRainfall.textContent = `${Number(res.rainfall_mm).toFixed(1)} mm`;
    el.resModelName.textContent = res.model_name || "Random Forest Regressor";
    el.resDate.textContent = res.created_at || "Just now";

    // Render benchmark bars
    const entries = [
      { label: "Your Plot Prediction", value: Number(res.predicted_yield), color: "#1b5e20" },
    ];
    if (res.karnataka_median_yield !== null && res.karnataka_median_yield !== undefined) {
      entries.push({ label: "Karnataka Historical Median", value: Number(res.karnataka_median_yield), color: "#4caf50" });
    }
    if (res.national_median_yield !== null && res.national_median_yield !== undefined) {
      entries.push({ label: "India Historical Median", value: Number(res.national_median_yield), color: "#e68a00" });
    }
    const maxVal = Math.max(...entries.map((e) => e.value), 0.1);
    el.benchmarkBars.innerHTML = entries
      .map((entry) => {
        const pct = Math.min(100, Math.max(4, (entry.value / maxVal) * 100));
        return `
          <div class="bar-row">
            <div class="bar-label-row">
              <span>${escapeHtml(entry.label)}</span>
              <span>${entry.value.toFixed(2)} t/ha</span>
            </div>
            <div class="bar-track">
              <div class="bar-fill" style="width: ${pct.toFixed(1)}%; background: ${entry.color};"></div>
            </div>
          </div>
        `;
      })
      .join("");

    const advisories = Array.isArray(res.advisories) ? res.advisories : [];
    el.resAdvisories.innerHTML = advisories.map((a) => `<li>${escapeHtml(a)}</li>`).join("");
  }

  async function loadHistory() {
    if (!state.token) {
      state.history = [];
      renderHistory();
      return;
    }
    try {
      const data = await apiFetch("/api/history", { auth: true });
      state.history = data.history || [];
      renderHistory();
    } catch (_) {
      // Ignore silent load errors if session expired
    }
  }

  function renderHistory() {
    const query = el.historySearch.value.trim().toLowerCase();
    const rows = query
      ? state.history.filter(
          (r) =>
            (r.crop || "").toLowerCase().includes(query) ||
            (r.location || "").toLowerCase().includes(query) ||
            (r.season || "").toLowerCase().includes(query)
        )
      : state.history;

    if (!rows.length) {
      el.historyEmpty.classList.remove("hidden");
      el.historyTableWrap.classList.add("hidden");
      el.historyBody.innerHTML = "";
      return;
    }

    el.historyEmpty.classList.add("hidden");
    el.historyTableWrap.classList.remove("hidden");

    el.historyBody.innerHTML = rows
      .map(
        (rec) => `
        <tr>
          <td><strong>${escapeHtml(rec.crop)}</strong></td>
          <td>${escapeHtml(rec.location)}</td>
          <td>${escapeHtml(rec.season)}</td>
          <td>${Number(rec.area_hectares).toFixed(3)}</td>
          <td><strong>${Number(rec.predicted_yield).toFixed(2)} t/ha</strong></td>
          <td>${Number(rec.expected_production).toFixed(2)} t</td>
          <td>${escapeHtml(rec.created_at || "")}</td>
          <td>
            <div class="row-actions">
              <button type="button" class="btn btn-outline btn-sm view-btn" data-id="${rec.id}">View</button>
              <button type="button" class="btn btn-danger-text del-btn" data-id="${rec.id}">Delete</button>
            </div>
          </td>
        </tr>
      `
      )
      .join("");

    document.querySelectorAll(".view-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const rec = state.history.find((h) => String(h.id) === btn.dataset.id);
        if (!rec) return;
        const inp = rec.input_data || {};
        renderPredictionResult({
          crop: rec.crop,
          location: rec.location,
          season: rec.season,
          area_input: inp.area_input ?? rec.area_hectares,
          area_unit: inp.area_unit ?? "hectares",
          area_hectares: rec.area_hectares,
          predicted_yield: rec.predicted_yield,
          expected_production: rec.expected_production,
          rainfall_mm: inp.rainfall_mm ?? 0,
          national_median_yield: inp.national_median_yield,
          karnataka_median_yield: inp.karnataka_median_yield,
          model_name: inp.model_name,
          advisories: inp.advisories || [],
          created_at: rec.created_at,
        });
        el.resultContent.scrollIntoView({ behavior: "smooth", block: "nearest" });
      });
    });

    document.querySelectorAll(".del-btn").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const id = btn.dataset.id;
        try {
          await apiFetch(`/api/history/${id}`, { method: "DELETE", auth: true });
          state.history = state.history.filter((h) => String(h.id) !== id);
          renderHistory();
        } catch (err) {
          showGlobalAlert(err.message, "error");
        }
      });
    });
  }

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  // Event Listeners
  el.cropSelect.addEventListener("change", () => {
    updateSeasonsForCrop();
    updateHistoricalRainfall();
  });

  el.stateSelect.addEventListener("change", () => {
    updateDistrictsForState();
    updateHistoricalRainfall();
  });

  el.districtSelect.addEventListener("change", updateHistoricalRainfall);
  el.seasonSelect.addEventListener("change", updateHistoricalRainfall);
  el.areaInput.addEventListener("input", updateConvertedAreaHint);
  el.areaUnitSelect.addEventListener("change", updateConvertedAreaHint);
  el.historySearch.addEventListener("input", renderHistory);
  el.refreshHistoryBtn.addEventListener("click", loadHistory);

  el.form.addEventListener("submit", async (e) => {
    e.preventDefault();
    setFormError(null);
    hideGlobalAlert();

    const areaVal = parseFloat(el.areaInput.value);
    if (!Number.isFinite(areaVal) || areaVal <= 0 || areaVal > 100000) {
      setFormError("Please enter a valid land area greater than 0 and at most 100,000.");
      return;
    }

    const rainRaw = el.rainfallInput.value.trim();
    const rainVal = rainRaw === "" ? null : parseFloat(rainRaw);
    if (rainVal !== null && (!Number.isFinite(rainVal) || rainVal < 0 || rainVal > 15000)) {
      setFormError("Rainfall (mm) must be between 0 and 15,000 mm.");
      return;
    }

    const yearRaw = el.yearInput.value.trim();
    const yearVal = yearRaw === "" ? null : parseInt(yearRaw, 10);
    if (yearVal !== null && (!Number.isFinite(yearVal) || yearVal < 1990 || yearVal > 2035)) {
      setFormError("Year must be between 1990 and 2035.");
      return;
    }

    el.predictBtn.disabled = true;
    el.predictSpinner.classList.remove("hidden");
    el.predictBtnText.textContent = "Predicting Yield...";

    try {
      await ensureAuthenticatedSession();
      const payload = {
        crop: el.cropSelect.value,
        state: el.stateSelect.value,
        district: el.districtSelect.value,
        season: el.seasonSelect.value,
        area: areaVal,
        area_unit: el.areaUnitSelect.value,
      };
      if (rainVal !== null) payload.rainfall_mm = rainVal;
      if (yearVal !== null) payload.year = yearVal;

      const result = await apiFetch("/api/predict", {
        method: "POST",
        auth: true,
        body: JSON.stringify(payload),
      });

      renderPredictionResult(result);
      await loadHistory();
    } catch (err) {
      setFormError(err.message);
    } finally {
      el.predictBtn.disabled = false;
      el.predictSpinner.classList.add("hidden");
      el.predictBtnText.textContent = "Predict Crop Yield";
    }
  });

  // Modal Events
  el.authBackdrop.addEventListener("click", closeAuthModal);
  el.closeAuthBtn.addEventListener("click", closeAuthModal);
  el.tabLogin.addEventListener("click", () => openAuthModal("login"));
  el.tabRegister.addEventListener("click", () => openAuthModal("register"));

  el.authForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    el.authError.classList.add("hidden");
    el.authSubmitBtn.disabled = true;
    el.authSpinner.classList.remove("hidden");

    try {
      const endpoint = state.authMode === "login" ? "/api/login" : "/api/register";
      const body =
        state.authMode === "login"
          ? { email: el.authEmail.value.trim(), password: el.authPassword.value }
          : {
              name: el.authName.value.trim(),
              email: el.authEmail.value.trim(),
              password: el.authPassword.value,
            };

      const data = await apiFetch(endpoint, {
        method: "POST",
        body: JSON.stringify(body),
      });
      saveSession(data.token, data.user);
      closeAuthModal();
      showGlobalAlert(`Welcome, ${data.user.name}!`, "info");
      await loadHistory();
    } catch (err) {
      el.authError.textContent = err.message;
      el.authError.classList.remove("hidden");
    } finally {
      el.authSubmitBtn.disabled = false;
      el.authSpinner.classList.add("hidden");
    }
  });

  el.demoLoginBtn.addEventListener("click", async () => {
    el.authError.classList.add("hidden");
    try {
      await ensureAuthenticatedSession();
      closeAuthModal();
      await loadHistory();
    } catch (err) {
      el.authError.textContent = err.message;
      el.authError.classList.remove("hidden");
    }
  });

  // Initialize App
  renderAuthControls();
  checkHealth();
  loadReferenceData();
  if (state.token) {
    loadHistory();
  }
})();
