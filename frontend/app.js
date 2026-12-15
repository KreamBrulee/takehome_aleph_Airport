// Plain fetch calls to the API. No libraries.
const $ = (id) => document.getElementById(id);

async function api(path, method = "GET") {
  const response = await fetch(path, { method });
  const body = await response.json();
  if (!response.ok) throw new Error(body.detail || "Request failed");
  return body;
}

const time = (iso) => (iso ? iso.slice(11, 16) : "no departure");
const percent = (x) => Math.round(x * 100) + "%";

function say(text) { $("message").textContent = text; }

function renderMetrics(m) {
  const cards = [
    ["Flights assigned", percent(m.assigned_rate.rate), `${m.assigned_rate.assigned} parked, ${m.assigned_rate.unassigned} not`],
    ["On a boarding bridge", percent(m.PLB_rate.rate), `${m.PLB_rate.on_plb} of ${m.PLB_rate.flights} flights`],
    ["Stand use", `PLB ${percent(m.stand_utilization.PLB)}`, `Remote ${percent(m.stand_utilization.REMOTE)}`],
    ["Bus passengers", `${m.bus_passengers.passengers.toLocaleString()} passengers`, Object.entries(m.bus_passengers.by_size).map(([size, v]) => `${size}: ${v.flights} flights, ${v.passengers.toLocaleString()}`).join(" | ")],
    ["Peak demand", `${m.peak_demand.aircraft} on stands`, `of ${m.peak_demand.stands} stands, at ${time(m.peak_demand.first_reached_at)}`],
  ];
  $("metrics").innerHTML = cards
    .map(([label, value, note]) => `<div class="metric"><small>${label}</small><b>${value}</b><small>${note}</small></div>`)
    .join("");
}

function flightRow(flight, standId, reason) {
  let chip = `<span class="chip none">Unassigned</span>`;
  if (standId) chip = `<span class="chip ${standId.startsWith("R") ? "remote" : ""}">Stand ${standId}</span>`;
  return `<div class="row">
    <div class="id">${flight.flight_id}</div>
    <div class="times">${time(flight.arrival)} &rarr; ${time(flight.departure)}
      <small>Size ${flight.aircraft_size || "unknown"}${reason ? " - " + reason : ""}</small></div>
    ${chip}</div>`;
}

async function loadFlights() {
  const stand = $("stand").value;
  let rows;
  if (stand) {
    const body = await api("/stands/" + stand);
    rows = body.flights.map((f) => flightRow(f, stand, ""));
  } else {
    const body = await api("/allocations");
    rows = body.allocations.map((a) => flightRow(a.flight, a.stand_id, a.reason || ""));
  }
  $("flights").innerHTML = rows.join("") || "<p>No flights.</p>";
}

async function loadIssues() {
  const issues = await api("/data-issues");
  $("issues").innerHTML =
    issues
      .map((i) => `<div class="row issue ${i.action === "dropped" ? "" : "fixed"}">
        <div class="id">Line ${i.line}</div>
        <div class="times">${i.file} ${i.record_id ? "- " + i.record_id : ""}<small>${i.reasons.join("; ")}</small></div>
        <span class="chip ${i.action === "dropped" ? "none" : "remote"}">${i.action}</span></div>`)
      .join("") || "<p>No data issues.</p>";
}

async function loadStands() {
  const body = await api("/allocations");
  const ids = ["C01", "C02", "C03", "R01", "R02"];
  const used = new Set(body.allocations.map((a) => a.stand_id).filter(Boolean));
  const current = $("stand").value;
  $("stand").innerHTML = `<option value="">All stands</option>` +
    [...new Set([...ids, ...used])].map((id) => `<option>${id}</option>`).join("");
  $("stand").value = current;
  $("ordering").value = body.ordering;
}

async function refresh() {
  try {
    await Promise.all([loadFlights(), loadIssues(), api("/metrics").then(renderMetrics)]);
  } catch (error) {
    say(error.message);
  }
}

$("search").addEventListener("submit", async (event) => {
  event.preventDefault();
  say("");
  try {
    const dataset = $("dataset").value.trim();
    if (dataset) {
      const loaded = await api("/flights/" + encodeURIComponent(dataset), "POST");
      say(`Loaded ${loaded.flights} flights, ${loaded.issues} data issues`);
    }
    await api("/allocations/" + $("ordering").value, "POST");
    await refresh();
  } catch (error) {
    say(error.message);
  }
});

document.querySelectorAll(".tab").forEach((tab) =>
  tab.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("active", t === tab));
    $("flights").hidden = tab.dataset.tab !== "flights";
    $("issues").hidden = tab.dataset.tab !== "issues";
  })
);

loadStands().then(refresh);
