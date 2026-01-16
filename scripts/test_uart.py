#!/usr/bin/env python3
"""
test_uart.py
Basic UART AT command tester for SIM7080

- Send AT commands via UART
- Receive responses and URC
- Print to console
- Save raw log for later comparison (MCU reference)

Author: NBIOT_RPI3
"""

import serial
import time
import os
from datetime import datetime

# ======================
# User Configuration
# ======================

UART_PORT = "/dev/serial0"   # RPI3: /dev/serial0
BAUDRATE = 115200
TIMEOUT = 0.2                # seconds (non-blocking style)

LOG_DIR = "../logs/raw"

# Basic AT command test set
AT_COMMANDS = [
    "AT",
    "ATE0",
    "ATI",
    "AT+CPIN?",
    "AT+CSQ",
    "AT+CEREG?"
]

# ======================
# Utility Functions
# ======================

def ensure_log_dir():
    if not os.path.exists(LOG_DIR):
        os.makedirs(LOG_DIR)

def open_log_file():
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"uart_raw_{timestamp}.log"
    return open(os.path.join(LOG_DIR, filename), "w", buffering=1)

def log_print(logf, text):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
    line = f"[{ts}] {text}"
    print(line)
    logf.write(line + "\n")

# ======================
# UART Functions
# ======================

def send_at(ser, logf, cmd):
    log_print(logf, f">>> {cmd}")
    ser.write((cmd + "\r\n").encode("utf-8"))

def read_uart(ser, logf, duration=2.0):
    """
    Read UART for a given duration (seconds)
    Capture normal responses and URC
    """
    start = time.time()
    buffer = ""

    while time.time() - start < duration:
        if ser.in_waiting:
            data = ser.read(ser.in_waiting).decode(errors="ignore")
            buffer += data

            for line in data.splitlines():
                if line.strip():
                    log_print(logf, f"<<< {line.strip()}")

        time.sleep(0.05)

    return buffer

# ======================
# Main Flow
# ======================

def main():
    ensure_log_dir()

    logf = open_log_file()
    log_print(logf, "===== UART AT Test Start =====")
    log_print(logf, f"Port={UART_PORT}, Baudrate={BAUDRATE}")

    try:
        ser = serial.Serial(
            port=UART_PORT,
            baudrate=BAUDRATE,
            timeout=TIMEOUT
        )
    except Exception as e:
        log_print(logf, f"ERROR: Cannot open UART: {e}")
        return

    time.sleep(0.5)

    # Clear any garbage data
    ser.reset_input_buffer()

    for cmd in AT_COMMANDS:
        send_at(ser, logf, cmd)
        read_uart(ser, logf, duration=2.0)
        time.sleep(0.5)

    log_print(logf, "===== UART AT Test End =====")

    ser.close()
    logf.close()

if __name__ == "__main__":
    main()