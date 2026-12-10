from flask import Flask, jsonify, render_template
import json
import threading
import time
from datetime import datetime, timezone

try:
    import serial
    from serial.tools import list_ports
except ImportError:
    serial = None
    list_ports = None

app = Flask(__name__)

# Change this if Windows assigns a different COM port.
SERIAL_PORT = "COM8"
BAUD_RATE = 115200

_lock = threading.Lock()
_state = {
    "connected": False,
    "port": SERIAL_PORT,
    "last_seen": None,
    "filled": 0,
    "empty": 0,
    "unknown": 3,
    "slots": [
        {"id": 1, "status": "UNKNOWN", "distance": None},
        {"id": 2, "status": "UNKNOWN", "distance": None},
        {"id": 3, "status": "UNKNOWN", "distance": None},
    ],
    "message": "Waiting for ESP32 data"
}

def parse_esp32_line(line):
    """Accept only the JSON lines emitted by the current ESP32 sketch."""
    try:
        payload = json.loads(line)
    except (json.JSONDecodeError, TypeError):
        return None

    if not isinstance(payload, dict) or not all(k in payload for k in ("filled", "empty", "unknown")):
        return None

    slots = []
    for i in range(1, 4):
        status = str(payload.get(f"slot{i}", "UNKNOWN")).upper()
        if status not in ("OCCUPIED", "EMPTY", "UNKNOWN"):
            status = "UNKNOWN"
        distance = payload.get(f"distance{i}")
        try:
            distance = float(distance) if distance is not None else None
        except (TypeError, ValueError):
            distance = None
        slots.append({"id": i, "status": status, "distance": distance})

    return {
        "filled": int(payload.get("filled", 0)),
        "empty": int(payload.get("empty", 0)),
        "unknown": int(payload.get("unknown", 3)),
        "slots": slots,
    }

def serial_reader():
    if serial is None:
        with _lock:
            _state["message"] = "pyserial is not installed"
        return

    while True:
        try:
            with serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1) as ser:
                # ESP32 may reset when serial port opens; allow it to boot.
                time.sleep(2)
                with _lock:
                    _state["connected"] = True
                    _state["message"] = f"Listening on {SERIAL_PORT}"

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
                    with _lock:
                        _state.update(parsed)
                        _state["connected"] = True
                        _state["last_seen"] = datetime.now(timezone.utc).isoformat()
                        _state["message"] = f"Live data received from {SERIAL_PORT}"
        except Exception as exc:
            with _lock:
                _state["connected"] = False
                _state["message"] = f"Waiting for {SERIAL_PORT}: {exc}"
            time.sleep(3)

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/status")
def api_status():
    with _lock:
        data = dict(_state)
        data["slots"] = [dict(slot) for slot in _state["slots"]]
    return jsonify(data)

@app.route("/api/ports")
def api_ports():
    if list_ports is None:
        return jsonify({"ports": [], "error": "pyserial is not installed"})
    return jsonify({"ports": [{"device": p.device, "description": p.description} for p in list_ports.comports()]})

if __name__ == "__main__":
    if serial is not None:
        threading.Thread(target=serial_reader, daemon=True).start()
    else:
        _state["message"] = "Install dependencies using setup.bat"
    app.run(host="127.0.0.1", port=5000, debug=False, threaded=True)
