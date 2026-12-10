from flask import Flask, jsonify, render_template_string
import json
import threading
import time
from datetime import datetime

import serial
from serial.tools import list_ports

app = Flask(__name__)

# Keep these settings matched to your ESP32 setup.
SERIAL_PORT = "COM8"
BAUD_RATE = 115200
TOTAL_SLOTS = 3
LIVE_TIMEOUT_SECONDS = 5

lock = threading.Lock()
state = {
    "last_seen": None,
    "last_seen_epoch": None,
    "filled": 0,
    "empty": 0,
    "unknown": TOTAL_SLOTS,
    "slots": [
        {"id": 1, "status": "UNKNOWN", "distance": None},
        {"id": 2, "status": "UNKNOWN", "distance": None},
        {"id": 3, "status": "UNKNOWN", "distance": None},
    ],
    "message": "Waiting for ESP32 data",
    "serial_error": None,
}


def parse_esp32_line(line):
    """Parse one JSON line emitted by ParkSense.ino."""
    try:
        payload = json.loads(line)
    except (json.JSONDecodeError, TypeError):
        return None

    if not isinstance(payload, dict):
        return None

    # Require the count fields used by the current ESP32 sketch.
    if not all(key in payload for key in ("filled", "empty", "unknown")):
        return None

    slots = []
    for slot_id in range(1, TOTAL_SLOTS + 1):
        status = str(payload.get(f"slot{slot_id}", "UNKNOWN")).upper()
        if status not in ("OCCUPIED", "EMPTY", "UNKNOWN"):
            status = "UNKNOWN"

        raw_distance = payload.get(f"distance{slot_id}")
        try:
            distance = float(raw_distance) if raw_distance is not None else None
        except (TypeError, ValueError):
            distance = None

        slots.append({
            "id": slot_id,
            "status": status,
            "distance": distance,
        })

    # Derive counts from slot statuses to keep the displayed totals consistent.
    filled = sum(slot["status"] == "OCCUPIED" for slot in slots)
    empty = sum(slot["status"] == "EMPTY" for slot in slots)
    unknown = TOTAL_SLOTS - filled - empty

    return {
        "filled": filled,
        "empty": empty,
        "unknown": unknown,
        "slots": slots,
    }


def serial_reader():
    """Continuously read JSON from the ESP32 USB serial port."""
    while True:
        try:
            with serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1) as ser:
                # The ESP32 may reset when the serial port opens.
                time.sleep(2)

                with lock:
                    state["message"] = f"Connected to {SERIAL_PORT}; waiting for data"
                    state["serial_error"] = None

                while True:
                    raw = ser.readline()
                    if not raw:
                        continue

                    line = raw.decode("utf-8", errors="ignore").strip()
                    if not line.startswith("{"):
                        continue

                    parsed = parse_esp32_line(line)
                    if parsed is None:
                        continue

                    now = time.time()
                    with lock:
                        state.update(parsed)
                        state["last_seen"] = datetime.now().astimezone().strftime("%I:%M:%S %p")
                        state["last_seen_epoch"] = now
                        state["message"] = f"Live readings received from {SERIAL_PORT}"
                        state["serial_error"] = None

        except Exception as exc:
            with lock:
                state["message"] = f"Cannot read {SERIAL_PORT}. Close Arduino Serial Monitor and check the USB connection."
                state["serial_error"] = str(exc)
            time.sleep(3)


@app.route("/")
def dashboard():
    return render_template_string(PAGE)


@app.route("/api/status")
def api_status():
    with lock:
        data = {
            "total": TOTAL_SLOTS,
            "filled": state["filled"],
            "empty": state["empty"],
            "unknown": state["unknown"],
            "slots": [dict(slot) for slot in state["slots"]],
            "last_seen": state["last_seen"],
            "message": state["message"],
            "serial_error": state["serial_error"],
            "port": SERIAL_PORT,
        }
        last_seen_epoch = state["last_seen_epoch"]

    data["connected"] = (
        last_seen_epoch is not None
        and (time.time() - last_seen_epoch) <= LIVE_TIMEOUT_SECONDS
    )
    return jsonify(data)


@app.route("/api/ports")
def api_ports():
    return jsonify({
        "ports": [
            {"device": port.device, "description": port.description}
            for port in list_ports.comports()
        ]
    })


PAGE = r"""
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ParkSense | Smart Parking Dashboard</title>
<style>
:root {
  color-scheme: dark;
  --bg: #080e19;
  --panel: #111b2a;
  --panel2: #152337;
  --border: #26364b;
  --text: #eef4ff;
  --muted: #94a5bd;
  --green: #4be0bd;
  --red: #ff718b;
  --amber: #ffc36b;
  --blue: #8cb5ff;
}
* { box-sizing: border-box; }
body {
  margin: 0; background: radial-gradient(ellipse at 20% 0%, #0c2529 0, var(--bg) 45%);
  color: var(--text); font-family: Inter, "Segoe UI", Arial, sans-serif;
  min-height: 100vh;
}
main { max-width: 1240px; margin: auto; padding: 36px 24px 56px; }
header { display:flex; align-items:center; justify-content:space-between; gap:24px; margin-bottom:30px; }
.eyebrow { color:var(--muted); letter-spacing:.18em; font-size:11px; font-weight:800; text-transform:uppercase; }
h1 { font-size:clamp(32px,5vw,54px); line-height:1.05; margin:12px 0; letter-spacing:-.04em; }
h1 span { color:var(--green); }
.subtitle { color:var(--muted); margin:0; font-size:16px; }
.connection { min-width:260px; max-width:340px; border:1px solid var(--border); border-radius:18px; padding:18px; background:var(--panel); display:flex; align-items:center; gap:14px; }
.dot { width:12px; height:12px; border-radius:50%; background:var(--amber); box-shadow:0 0 0 5px #ffc36b18; flex-shrink:0; }
.dot.online { background:var(--green); box-shadow:0 0 0 5px #4be0bd18; }
.status-label { font-size:11px; color:var(--muted); letter-spacing:.16em; font-weight:800; }
.status-main { font-size:17px; font-weight:800; margin:5px 0; }
.small { color:var(--muted); font-size:12px; line-height:1.5; }
.metrics { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:16px; margin:28px 0 42px; }
.metric { background:linear-gradient(145deg,var(--panel2),var(--panel)); border:1px solid var(--border); border-radius:20px; padding:23px; }
.metric-head { display:flex; justify-content:space-between; color:var(--muted); align-items:center; gap:10px; }
.metric-icon { width:38px; height:38px; display:grid; place-items:center; border-radius:12px; background:#8cb5ff18; color:var(--blue); font-size:20px; }
.metric:nth-child(2) .metric-icon { background:#ff718b18; color:var(--red); }
.metric:nth-child(3) .metric-icon { background:#4be0bd18; color:var(--green); }
.metric-number { font-size:38px; font-weight:850; letter-spacing:-.04em; margin:18px 0 5px; }
.section-head { display:flex; align-items:end; justify-content:space-between; gap:16px; margin-bottom:18px; }
h2 { margin:8px 0 0; font-size:28px; letter-spacing:-.03em; }
.slots { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:16px; }
.slot { border:1px solid var(--border); border-radius:20px; background:linear-gradient(155deg,#142033,#0e1725); padding:22px; min-width:0; }
.slot-top { display:flex; justify-content:space-between; gap:12px; align-items:center; }
.slot-name { color:var(--muted); font-size:12px; letter-spacing:.14em; font-weight:800; }
.chip { padding:7px 10px; border-radius:8px; font-size:11px; font-weight:850; letter-spacing:.05em; background:#ffc36b18; color:var(--amber); }
.chip.occupied { background:#ff718b18; color:var(--red); }
.chip.empty { background:#4be0bd18; color:var(--green); }
.bay { margin:20px auto; width:130px; height:125px; border:2px dashed #52657d; border-bottom:0; border-radius:10px 10px 0 0; display:grid; place-items:center; color:#7187a2; font-size:43px; font-weight:800; }
.bay.occupied { border-color:#ff718b99; color:var(--red); }
.bay.empty { border-color:#4be0bd99; color:var(--green); }
.slot-bottom { border-top:1px solid var(--border); padding-top:16px; display:flex; align-items:end; justify-content:space-between; gap:10px; }
.slot-bottom h3 { margin:0 0 5px; font-size:20px; }
.distance { text-align:right; white-space:nowrap; }
.distance strong { font-size:24px; }
.distance span { display:block; font-size:11px; color:var(--muted); }
.footer { color:var(--muted); font-size:12px; margin-top:22px; }
@media (max-width:850px) { header { align-items:flex-start; flex-direction:column; } .connection { max-width:none; width:100%; } .slots { grid-template-columns:1fr; } }
@media (max-width:650px) { main { padding:24px 14px 40px; } .metrics { grid-template-columns:1fr; } .metric { padding:18px; } }
</style>
</head>
<body>
<main>
  <header>
    <div>
      <div class="eyebrow">Parking overview</div>
      <h1>Your parking lot,<br><span>at a glance.</span></h1>
      <p class="subtitle">Live occupancy from your ESP32 and ultrasonic sensors.</p>
    </div>
    <div class="connection">
      <div id="connectionDot" class="dot"></div>
      <div>
        <div class="status-label">SYSTEM STATUS</div>
        <div id="systemStatus" class="status-main">Connecting…</div>
        <div id="lastReading" class="small">Waiting for first reading</div>
      </div>
    </div>
  </header>

  <section class="metrics">
    <article class="metric">
      <div class="metric-head"><span>Total capacity</span><span class="metric-icon">▤</span></div>
      <div id="totalCount" class="metric-number">03</div>
      <div class="small">Fixed parking capacity</div>
    </article>
    <article class="metric">
      <div class="metric-head"><span>Filled</span><span class="metric-icon">▰</span></div>
      <div id="filledCount" class="metric-number">—</div>
      <div class="small">Currently occupied</div>
    </article>
    <article class="metric">
      <div class="metric-head"><span>Empty</span><span class="metric-icon">✓</span></div>
      <div id="emptyCount" class="metric-number">—</div>
      <div class="small">Available to park</div>
    </article>
  </section>

  <section>
    <div class="section-head">
      <div><div class="eyebrow">Live monitoring</div><h2>Parking spaces</h2></div>
      <div class="small">Refreshes every second</div>
    </div>
    <div id="slotsGrid" class="slots"></div>
    <div id="message" class="footer">Starting serial reader…</div>
  </section>
</main>

<script>
const byId = (id) => document.getElementById(id);

function slotCard(slot) {
  const status = ["OCCUPIED", "EMPTY", "UNKNOWN"].includes(slot.status) ? slot.status : "UNKNOWN";
  const cssStatus = status.toLowerCase();
  const label = status === "OCCUPIED" ? "FILLED" : status === "EMPTY" ? "EMPTY" : "WAITING";
  const distance = typeof slot.distance === "number" && Number.isFinite(slot.distance)
    ? slot.distance.toFixed(1) : "—";
  return `
    <article class="slot">
      <div class="slot-top">
        <span class="slot-name">SLOT ${String(slot.id).padStart(2, "0")}</span>
        <span class="chip ${cssStatus}">${label}</span>
      </div>
      <div class="bay ${cssStatus}">${status === "OCCUPIED" ? "●" : status === "EMPTY" ? "✓" : "P"}</div>
      <div class="slot-bottom">
        <div><h3>Slot ${slot.id}</h3><div class="small">Ultrasonic sensor ${slot.id}</div></div>
        <div class="distance"><strong>${distance}</strong><span>cm away</span></div>
      </div>
    </article>`;
}

async function refreshDashboard() {
  try {
    const response = await fetch("/api/status", { cache: "no-store" });
    if (!response.ok) throw new Error("Flask returned HTTP " + response.status);
    const data = await response.json();

    byId("totalCount").textContent = String(data.total ?? 3).padStart(2, "0");
    byId("filledCount").textContent = String(data.filled ?? 0).padStart(2, "0");
    byId("emptyCount").textContent = String(data.empty ?? 0).padStart(2, "0");

    const connected = Boolean(data.connected);
    byId("connectionDot").className = "dot" + (connected ? " online" : "");
    byId("systemStatus").textContent = connected ? "Connected · Live data" : "Waiting for ESP32";
    byId("lastReading").textContent = data.last_seen
      ? "Last reading " + data.last_seen
      : "No readings received yet";

    byId("slotsGrid").innerHTML = (data.slots || []).map(slotCard).join("");
    byId("message").textContent = connected
      ? `Receiving live readings from ${data.port || "the ESP32"}.`
      : (data.message || "Waiting for fresh readings. Check USB, COM port, and close Arduino Serial Monitor.");
  } catch (error) {
    byId("connectionDot").className = "dot";
    byId("systemStatus").textContent = "Flask unavailable";
    byId("message").textContent = "Cannot reach Flask. Check that the server terminal is running.";
    console.error("Dashboard refresh failed:", error);
  }
}

refreshDashboard();
setInterval(refreshDashboard, 1000);
</script>
</body>
</html>
"""


if __name__ == "__main__":
    threading.Thread(target=serial_reader, daemon=True).start()
    print(f"Starting ParkSense dashboard on http://127.0.0.1:5000")
    print(f"Reading ESP32 data from {SERIAL_PORT} at {BAUD_RATE} baud.")
    print("Close Arduino Serial Monitor before starting this server.")
    app.run(host="127.0.0.1", port=5000, debug=False, threaded=True)
