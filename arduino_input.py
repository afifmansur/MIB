import serial, time

PORT = "COM5"
BAUD = 9600

ser = serial.Serial(PORT, BAUD, timeout=1)
time.sleep(2)

def read_line():
    raw = ser.readline().decode(errors="ignore").strip()
    if not raw:
        return None

    parts = raw.split(",")
    if len(parts) != 5:
        return None

    motor = parts[0]
    if motor not in ("M1", "M2"):
        return None

    try:
        temp = float(parts[1])
        vib  = float(parts[2])
        volt = float(parts[3])
        sound= float(parts[4])
        return motor, temp, vib, volt, sound
    except:
        return None