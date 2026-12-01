const $ = (selector) => document.querySelector(selector);

function escapeHTML(value) {
  return String(value ?? "").replace(/[&<>"']/g, (character) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  })[character]);
}

function number(value) {
  return Number(value || 0).toLocaleString();
}

function showToast(message) {
  const toast = $("#toast");
  toast.textContent = message;
  toast.classList.add("visible");
  window.clearTimeout(showToast.timer);
  showToast.timer = window.setTimeout(() => toast.classList.remove("visible"), 5000);
}

async function getJSON(url) {
  const response = await fetch(url, { cache: "no-store" });
  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const payload = await response.json();
      if (payload.error) detail = payload.error;
    } catch (_) {
      // Keep the HTTP status message if the response is not JSON.
    }
    throw new Error(detail);
  }
  return response.json();
}

function renderSummary(summary) {
  $("#stationCount").textContent = number(summary.station_count);
  $("#bikeCount").textContent = number(summary.total_bikes);
  $("#lowCount").textContent = number(summary.low_availability_stations);
  $("#dockCount").textContent = number(summary.total_docks);
  $("#bikeSplit").textContent = `${number(summary.mechanical_bikes)} mechanical · ${number(summary.electric_bikes)} electric`;

  if (summary.last_collected_at) {
    const date = new Date(summary.last_collected_at);
    $("#lastUpdated").textContent = `Last collected: ${date.toLocaleString()}`;
  } else {
    $("#lastUpdated").textContent = "No snapshot collected yet";
  }
}

function renderStations(stations) {
  const body = $("#stationRows");
  if (!stations.length) {
    body.innerHTML = '<tr><td colspan="7" class="empty-cell">No stations match this filter. Collect a snapshot if the database is empty.</td></tr>';
    return;
  }

  body.innerHTML = stations.map((station) => {
    const low = Number(station.bikes_available) <= 2;
    const status = station.is_installed === 0 || station.is_renting === 0
      ? '<span class="status-pill closed">Not renting</span>'
      : low
        ? '<span class="status-pill low">Low availability</span>'
        : '<span class="status-pill">Available</span>';

    return `<tr>
      <td>${escapeHTML(station.name)}</td>
      <td>${number(station.bikes_available)}</td>
      <td>${number(station.mechanical_bikes)}</td>
      <td>${number(station.electric_bikes)}</td>
      <td>${number(station.docks_available)}</td>
      <td>${station.capacity == null ? "—" : number(station.capacity)}</td>
      <td>${status}</td>
    </tr>`;
  }).join("");
}

function updateChart(imageSelector, emptySelector, endpoint, message) {
  const image = $(imageSelector);
  const empty = $(emptySelector);
  image.onload = () => {
    image.hidden = false;
    empty.hidden = true;
  };
  image.onerror = () => {
    image.hidden = true;
    empty.hidden = false;
    empty.textContent = message;
  };
  image.src = `${endpoint}?t=${Date.now()}`;
}

async function loadDashboard() {
  const refresh = $("#refreshButton");
  refresh.disabled = true;
  refresh.textContent = "Refreshing…";
  try {
    const [summary, stations] = await Promise.all([
      getJSON("/api/summary"),
      getJSON(stationURL())
    ]);
    renderSummary(summary);
    renderStations(stations);
    updateChart(
      "#stationChart", "#stationChartEmpty", "/api/charts/stations.png",
      "No chart available yet. Run the collector first."
    );
    updateChart(
      "#historyChart", "#historyChartEmpty", "/api/charts/history.png",
      "No history chart available yet. Collect more than one snapshot."
    );
    if (!summary.has_data) {
      showToast("No data collected yet. Run python collector.py in the terminal.");
    }
  } catch (error) {
    showToast(error.message);
    $("#stationRows").innerHTML = `<tr><td colspan="7" class="empty-cell">${escapeHTML(error.message)}</td></tr>`;
  } finally {
    refresh.disabled = false;
    refresh.textContent = "Refresh dashboard";
  }
}

function stationURL() {
  const search = encodeURIComponent($("#stationSearch").value.trim());
  const availability = encodeURIComponent($("#availabilityFilter").value);
  return `/api/stations?search=${search}&availability=${availability}`;
}

let filterTimer;
function scheduleStationReload() {
  window.clearTimeout(filterTimer);
  filterTimer = window.setTimeout(async () => {
    try {
      renderStations(await getJSON(stationURL()));
    } catch (error) {
      showToast(error.message);
    }
  }, 220);
}

$("#refreshButton").addEventListener("click", loadDashboard);
$("#stationSearch").addEventListener("input", scheduleStationReload);
$("#availabilityFilter").addEventListener("change", scheduleStationReload);

loadDashboard();
