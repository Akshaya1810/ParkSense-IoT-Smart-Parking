PARKSENSE LOCAL DASHBOARD
=========================

WHAT IT DOES
- Reads JSON lines from the ESP32 over USB serial.
- Displays total occupied, available and unknown slots.
- Shows each slot's state and distance.
- Refreshes the browser dashboard every second.
- Runs locally on your Windows laptop.

REQUIREMENTS
- Python 3.10+ recommended
- ESP32 connected over USB
- ESP32 sketch sends one JSON object per line at 115200 baud
- Default serial port: COM8

FIRST TIME
1. Extract this ZIP to a normal folder, for example:
   C:\Users\YourName\Documents\ParkSense_Dashboard
2. Close Arduino IDE Serial Monitor. Only one program can use COM8 at a time.
3. Double-click setup.bat and wait for installation to finish.
4. Double-click start.bat.
5. Open http://127.0.0.1:5000 in your browser.

EVERY TIME AFTER SETUP
1. Connect ESP32 over USB.
2. Close Arduino Serial Monitor.
3. Double-click start.bat.
4. Open http://127.0.0.1:5000.

IF YOUR ESP32 PORT IS NOT COM8
- Open Windows Device Manager > Ports (COM & LPT).
- Find USB-SERIAL CH340 (COMx).
- Open app.py in Notepad and change SERIAL_PORT = "COM8" to the correct port.
- Save and restart start.bat.

IF THE DASHBOARD SAYS ESP32 DISCONNECTED
- Confirm the ESP32 is plugged in.
- Close Arduino Serial Monitor and any other serial program.
- Confirm COM8 (or your actual port) in Device Manager.
- Check that the ESP32 sketch is sending JSON at 115200 baud.
- Restart the Flask server.

NOTES
- This uses USB serial; it does not require Wi-Fi or cloud access.
- The page itself is served locally at 127.0.0.1:5000.
- Google Fonts are optional styling; the page works without them.
- Do not expose this development server to the public internet.
