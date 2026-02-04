# ================================
# MIB – MACHINE INTENT BOX SERVER
# ================================

from flask import Flask, render_template, jsonify, request
from arduino_input import read_line
from logic import determine_state
from ai_backend import ask_ai

from collections import deque
from datetime import datetime
import threading
import time

# ================================
# FLASK APP
# ================================
app = Flask(__name__)

# ================================
# MOTOR DATA STRUCTURE
# ================================
motors = {
    "M1": {
        "current": None,   # IMPORTANT: start as None
        "history": deque(maxlen=300)
    },
    "M2": {
        "current": None,
        "history": deque(maxlen=300)
    }
}

lock = threading.Lock()

# ================================
# BACKGROUND SERIAL READER
# ================================
def reader_thread():
    print("System Feedback: Awaiting sensor data...")

    while True:
        data = read_line()
        if not data:
            time.sleep(0.2)
            continue

        motor, temp, vib, volt, sound = data
        state = determine_state(motor, temp, vib, volt, sound)

        payload = {
            "temp": round(temp, 2),
            "vib": round(vib, 3),
            "volt": round(volt, 2),
            "sound": round(sound, 2),
            "state": state,
            "ts": datetime.now().strftime("%H:%M:%S")
        }

        with lock:
            motors[motor]["current"] = payload
            motors[motor]["history"].append(payload)

        time.sleep(0.2)


threading.Thread(target=reader_thread, daemon=True).start()

# ================================
# ROUTES – PAGES
# ================================
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/motor/<motor>")
def motor_page(motor):
    if motor not in motors:
        return "Invalid Motor", 404
    return render_template("motor.html", motor=motor)

# ================================
# ROUTES – DATA API
# ================================
@app.route("/data/<motor>")
def motor_data(motor):
    if motor not in motors:
        return jsonify({})

    with lock:
        current = motors[motor]["current"]

    # VERY IMPORTANT → prevents blank graphs
    if current is None:
        return jsonify({
            "temp": 0,
            "vib": 0,
            "volt": 0,
            "sound": 0,
            "state": "WAITING"
        })

    return jsonify(current)


@app.route("/history/<motor>")
def motor_history(motor):
    if motor not in motors:
        return jsonify([])

    with lock:
        return jsonify(list(motors[motor]["history"]))

# ================================
# ROUTES – AI CHATBOT
# ================================
@app.route("/ai/<motor>")
def ai_chat(motor):
    question = request.args.get("q", "").strip()

    if motor not in motors:
        return "Invalid motor"

    if not question:
        return "Ask a question about machine condition"

    with lock:
        current = motors[motor]["current"]
        history = list(motors[motor]["history"])

    if current is None:
        return "No sensor data yet. Please wait..."

    reply = ask_ai(
        motor=motor,
        state=current["state"],
        temp=current["temp"],
        vib=current["vib"],
        volt=current["volt"],
        sound=current["sound"],
        history=history,
        question=question
    )

    return reply


# ================================
# MAIN
# ================================
if __name__ == "__main__":
    print("MIB Server Started")
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True,
        use_reloader=False
    )