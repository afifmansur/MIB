# ================================
# MIB – AI BACKEND (ADVANCED)
# ================================

import os
from openai import OpenAI

# ================================
# OPENROUTER CLIENT
# ================================
client = None
if os.getenv("OPENROUTER_API_KEY"):
    client = OpenAI(
        api_key=os.getenv("OPENROUTER_API_KEY"),
        base_url="https://openrouter.ai/api/v1"
    )

# ================================
# INTENT DETECTION
# ================================
def detect_intent(question: str) -> str:
    q = question.lower()

    if any(w in q for w in ["what should", "what will", "action", "do now", "stop", "shutdown"]):
        return "ACTION"

    if any(w in q for w in ["why", "cause", "reason"]):
        return "CAUSE"

    if any(w in q for w in ["future", "fail", "damage", "predict"]):
        return "PREDICTION"

    if any(w in q for w in ["status", "condition", "health"]):
        return "STATUS"

    return "GENERAL"

# ================================
# SEVERITY ENGINE
# ================================
def calculate_severity(temp, vib, volt, sound, dV, dT):
    if volt == 0:
        return "UNKNOWN"

    if volt < 200 or volt > 260:
        return "HIGH"

    if temp > 80 or vib > 0.6 or sound > 0.8:
        return "HIGH"

    if abs(dV) > 5 or abs(dT) > 2:
        return "MEDIUM"

    return "LOW"

# ================================
# MAIN AI FUNCTION
# ================================
def ask_ai(motor, state, temp, vib, volt, sound, history, question):

    # ----------------------------
    # NO AI KEY → LOGIC ONLY
    # ----------------------------
    if client is None:
        return (
            f"Motor {motor} Status\n"
            f"State: {state}\n"
            f"Temp: {temp:.1f}°C | Vib: {vib:.3f} | Volt: {volt:.1f}V | Sound: {sound:.2f}\n"
            "AI not enabled. Rule-based monitoring active."
        )

    # ----------------------------
    # INTENT
    # ----------------------------
    intent = detect_intent(question)

    # ----------------------------
    # DELTA ANALYSIS
    # ----------------------------
    if len(history) >= 2:
        prev = history[-2]
        dV = volt - prev["volt"]
        dT = temp - prev["temp"]
        dVib = vib - prev["vib"]
    else:
        dV = dT = dVib = 0

    # ----------------------------
    # SEVERITY
    # ----------------------------
    severity = calculate_severity(temp, vib, volt, sound, dV, dT)

    # ============================
    # HARD ACTION MODE (NO AI)
    # ============================
    if intent == "ACTION":
        if severity == "HIGH":
            return (
                "IMMEDIATE ACTION REQUIRED\n"
                "- Voltage or mechanical parameters are unsafe\n"
                "- Stop the motor if possible\n"
                "- Inspect power supply, wiring, and load\n"
                "- Continued operation may cause damage"
            )

        if severity == "MEDIUM":
            return (
                "CAUTION ADVISED\n"
                "- Parameters are drifting from normal\n"
                "- Schedule inspection\n"
                "- Increase monitoring frequency"
            )

        return (
            "NO IMMEDIATE ACTION REQUIRED\n"
            "- Motor operating within acceptable limits\n"
            "- Continue normal monitoring"
        )

    # ============================
    # AI ANALYSIS MODE
    # ============================

    # -------- HISTORY SUMMARY --------
    history_text = "\n".join([
        f"{h['ts']} | T:{h['temp']:.1f} V:{h['vib']:.3f} Volt:{h['volt']:.1f} S:{h['sound']:.2f}"
        for h in history[-6:]
    ])

    # -------- SYSTEM PROMPT --------
    system_prompt = (
        "You are an industrial machine intelligence system.\n"
        "Analyze trends, changes, and operational risk.\n"
        "Respond differently if data changes.\n"
        "Avoid repeating previous conclusions unless justified."
    )

    # -------- USER PROMPT --------
    user_prompt = f"""
Motor ID: {motor}

CURRENT VALUES:
Temperature: {temp:.1f} °C
Vibration: {vib:.3f}
Voltage: {volt:.1f} V
Sound: {sound:.2f}

DELTA ANALYSIS:
ΔVoltage: {dV:.1f}
ΔTemperature: {dT:.1f}
ΔVibration: {dVib:.3f}

CURRENT STATE:
{state}

SEVERITY:
{severity}

RECENT HISTORY:
{history_text}

USER QUESTION:
{question}

RESPONSE RULES:
- LOW → reassure
- MEDIUM → caution + monitoring advice
- HIGH → warning + consequences
"""

    # -------- AI CALL --------
    try:
        response = client.chat.completions.create(
            model="openai/gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.35
        )

        return response.choices[0].message.content.strip()

    except Exception:
        return (
            "AI unavailable.\n"
            f"Motor {motor} | State: {state} | Severity: {severity}"
        )