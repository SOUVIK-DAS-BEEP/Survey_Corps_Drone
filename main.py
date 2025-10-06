import machine
import time
from machine import Pin, I2C

# --- MQ135 Gas Sensor Setup ---
mq135 = machine.ADC(machine.Pin(34))
mq135.atten(machine.ADC.ATTN_11DB)
try:
    mq135.width(machine.ADC.WIDTH_12BIT)  # 0..4095
except Exception:
    pass

def read_gas_raw():
    raw = mq135.read()
    voltage = (raw / 4095.0) * 3.3
    return raw, voltage

def read_gas_ppm():
    raw, _ = read_gas_raw()
    ppm = (raw / 4095.0) * 1000
    return ppm

# --- MLX90614 IR Temperature Setup ---
i2c = I2C(0, scl=Pin(22), sda=Pin(21), freq=100000)
MLX_ADDR = 0x5A

def mlx_present():
    try:
        return MLX_ADDR in i2c.scan()
    except Exception as e:
        print("I2C scan error:", e)
        return False

def read_temp():
    try:
        raw = i2c.readfrom_mem(MLX_ADDR, 0x07, 2)
        val = int.from_bytes(raw, 'little')
        return val * 0.02 - 273.15
    except Exception:
        return None

# --- Buzzer (non-blocking) ---
# BUZZER_PIN = 26
# buzzer = Pin(BUZZER_PIN, Pin.OUT)
# buzzer.value(0)

# _buzz_end = 0
# def buzz(duration_s):
#     global _buzz_end
#     buzzer.value(1)
#     _buzz_end = time.time() + duration_s

# def buzzer_update():
#     global _buzz_end
#     if _buzz_end and time.time() >= _buzz_end:
#         buzzer.value(0)
#         _buzz_end = 0

# --- Thresholds & timing ---
TEMP_LIMIT = 45.0
GAS_RAW_LIMIT = 800
# ALERT_DURATION = 2
ALERT_COOLDOWN = 10

def trigger_alert(reason):
    print("ALERT:", reason)
    # buzz(ALERT_DURATION)  # Disabled buzzer

def main():
    last_alert = 0
    print("Starting monitoring...")
    print("I2C devices:", i2c.scan())

    if not mlx_present():
        print("MLX90614 not detected at address", hex(MLX_ADDR))

    try:
        while True:
            # buzzer_update()  # Disabled

            raw, v = read_gas_raw()
            ppm = read_gas_ppm()
            temp = read_temp()
            now = time.time()

            temp_str = "{:.2f}C".format(temp) if temp is not None else "N/A"
            print("MQ135 raw:{:d} ({:.2f}V) | approx_ppm:{:.1f} | MLX:{}".format(raw, v, ppm, temp_str))

            gas_trigger = raw > GAS_RAW_LIMIT
            temp_trigger = (temp is not None) and (temp > TEMP_LIMIT)

            if (gas_trigger or temp_trigger) and (now - last_alert > ALERT_COOLDOWN):
                reasons = []
                if gas_trigger: reasons.append("gas")
                if temp_trigger: reasons.append("temp")
                trigger_alert(", ".join(reasons))
                last_alert = now

            time.sleep(1)

    except KeyboardInterrupt:
        print("Stopped by user")
    finally:
        # buzzer.value(0)  # Disabled
        print("Cleanup done")

if __name__ == "__main__":
    main()
