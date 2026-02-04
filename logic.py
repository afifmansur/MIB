from collections import deque

WINDOW = 10
MIN_SAMPLES = 5

temp_hist  = {"M1": deque(maxlen=WINDOW), "M2": deque(maxlen=WINDOW)}
vib_hist   = {"M1": deque(maxlen=WINDOW), "M2": deque(maxlen=WINDOW)}
volt_hist  = {"M1": deque(maxlen=WINDOW), "M2": deque(maxlen=WINDOW)}
sound_hist = {"M1": deque(maxlen=WINDOW), "M2": deque(maxlen=WINDOW)}

def determine_state(motor, temp, vib, volt, sound):

    temp_hist[motor].append(temp)
    vib_hist[motor].append(vib)
    volt_hist[motor].append(volt)
    sound_hist[motor].append(sound)

    if len(temp_hist[motor]) < MIN_SAMPLES:
        return "INITIALIZING"

    t_avg = sum(temp_hist[motor]) / len(temp_hist[motor])
    v_avg = sum(vib_hist[motor]) / len(vib_hist[motor])
    s_avg = sum(sound_hist[motor]) / len(sound_hist[motor])
    vt_avg = sum(volt_hist[motor]) / len(volt_hist[motor])

    if v_avg < 0.05 and s_avg < 0.1:
        return "IDLE"

    if t_avg < 70 and v_avg < 0.3 and s_avg < 0.5 and (vt_avg == 0 or 210 <= vt_avg <= 250):
        return "NORMAL"

    if v_avg >= 0.3 and v_avg < 0.6:
        return "LOAD CHANGE"

    if s_avg > 0.6:
        return "MECHANICAL NOISE"

    if t_avg > 75:
        return "THERMAL STRESS"

    if vt_avg != 0 and (vt_avg < 200 or vt_avg > 260):
        return "VOLTAGE ANOMALY"

    return "PRE-FAULT"
