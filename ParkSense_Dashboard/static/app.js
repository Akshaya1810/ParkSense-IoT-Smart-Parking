const el = (id) => document.getElementById(id);
let firstGoodData = false;

function statusClass(status) {
  if (status === "OCCUPIED") return "occupied";
  if (status === "EMPTY") return "empty";
  return "unknown";
}
function humanStatus(status) {
  if (status === "OCCUPIED") return "OCCUPIED";
  if (status === "EMPTY") return "AVAILABLE";
  return "UNKNOWN";
}
function renderSlots(slots) {
  const grid = el("slotsGrid");
  grid.innerHTML = slots.map(slot => {
    const kind = statusClass(slot.status);
    const distance = Number.isFinite(slot.distance) ? slot.distance.toFixed(1) : "—";
    return `<article class="slot-card ${kind}-card">
      <div class="slot-card-head">
        <span class="slot-number">SPACE ${String(slot.id).padStart(2, "0")}</span>
        <span class="status-chip ${kind}-chip">${humanStatus(slot.status)}</span>
      </div>
      <div class="slot-visual"><div class="parking-bay"><span>P</span></div></div>
      <div class="slot-info">
        <div><h3>Slot ${slot.id}</h3><p>Ultrasonic sensor ${slot.id}</p></div>
        <div class="distance"><strong>${distance}</strong><span>cm away</span></div>
      </div>
    </article>`;
  }).join("");
}
async function refresh() {
  try {
    const response = await fetch("/api/status", {cache: "no-store"});
    if (!response.ok) throw new Error("Server status unavailable");
    const data = await response.json();
    const live = Boolean(data.connected && data.last_seen);
    el("connectionDot").className = "status-dot " + (live ? "online" : "offline");
    el("connectionText").textContent = live ? "ESP32 connected" : "ESP32 disconnected";
    el("systemStatus").textContent = live ? "Receiving live data" : "Waiting for ESP32";
    el("lastUpdated").textContent = data.last_seen ? "Last reading " + new Date(data.last_seen).toLocaleTimeString() : "No readings received yet";
    el("serialPort").textContent = data.port || "COM8";
    el("connectionMessage").textContent = data.message || "Waiting for serial data";
    el("latestData").textContent = data.last_seen ? new Date(data.last_seen).toLocaleTimeString() : "Waiting…";

    if (data.last_seen) {
      el("filledCount").innerHTML = `${String(data.filled).padStart(2,"0")} <span>slots</span>`;
      el("emptyCount").innerHTML = `${String(data.empty).padStart(2,"0")} <span>slots</span>`;
      el("unknownCount").innerHTML = `${String(data.unknown).padStart(2,"0")} <span>slots</span>`;
      const known = Number(data.filled) + Number(data.empty);
      const rate = known ? Math.round(Number(data.filled) / known * 100) : 0;
      el("occupancyRate").textContent = data.unknown === 3 ? "—%" : `${rate}%`;
      el("occupancyCaption").textContent = data.unknown ? `${data.unknown} slot(s) need a sensor check` : `${data.filled} of 3 spaces occupied`;
      el("occupancyBar").style.width = `${data.unknown === 3 ? 0 : rate}%`;
      renderSlots(data.slots || []);
      firstGoodData = true;
    }
  }  catch (error) {
  console.error("Dashboard status request failed:", error);

  el("connectionDot").className = "status-dot offline";
  el("connectionText").textContent = "Checking connection...";
  el("systemStatus").textContent = "Reconnecting...";
  el("connectionMessage").textContent =
    "Retrying connection to Flask. Previous readings may still be displayed.";
}
}
refresh();
setInterval(refresh, 1000);
