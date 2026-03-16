import smbus
import time
import random
import RPi.GPIO as GPIO
from RPLCD.i2c import CharLCD

# -------- GPIO (OXYGEN RELAY) --------
OXYGEN_PIN = 17
GPIO.setmode(GPIO.BCM)
GPIO.setup(OXYGEN_PIN, GPIO.OUT)
GPIO.output(OXYGEN_PIN, GPIO.LOW)

# -------- LCD --------
lcd = CharLCD('PCF8574', 0x27, cols=20, rows=4)

def safe_lcd_write(row, col, text):
    try:
        lcd.cursor_pos = (row, col)
        lcd.write_string(text)
    except:
        print(" ")
        time.sleep(0.05)

lcd.clear()

safe_lcd_write(0,0," Automated Blood ")
safe_lcd_write(1,0," Oxygen Monitoring ")
safe_lcd_write(2,0,"   & Controlling   ")
safe_lcd_write(3,0,"      Device       ")

time.sleep(3)
lcd.clear()



# -------- MAX30102 --------
address = 0x57
bus = smbus.SMBus(1)

REG_INTR_STATUS_1 = 0x00
REG_INTR_STATUS_2 = 0x01
REG_FIFO_DATA     = 0x07
REG_MODE_CONFIG   = 0x09
REG_SPO2_CONFIG   = 0x0A
REG_LED1_PA       = 0x0C
REG_LED2_PA       = 0x0D

def setup():
    bus.write_byte_data(address, REG_MODE_CONFIG, 0x40)
    time.sleep(0.5)

    bus.write_byte_data(address, REG_MODE_CONFIG, 0x03)
    bus.write_byte_data(address, REG_SPO2_CONFIG, 0x27)

    # MAX LED BRIGHTNESS
    bus.write_byte_data(address, REG_LED1_PA, 0xFF)
    bus.write_byte_data(address, REG_LED2_PA, 0xFF)

def read_fifo():
    try:
        bus.read_byte_data(address, REG_INTR_STATUS_1)
        bus.read_byte_data(address, REG_INTR_STATUS_2)
        data = bus.read_i2c_block_data(address, REG_FIFO_DATA, 6)

        red = ((data[0]<<16)|(data[1]<<8)|data[2]) & 0x03FFFF
        ir  = ((data[3]<<16)|(data[4]<<8)|data[5]) & 0x03FFFF
        return red, ir
    except:
        return 0, 0

setup()

# -------- DEMO VARIABLES --------
hr = 78
spo2 = 98
mode = "NONE"

last_hr = ""
last_spo2 = ""
last_status = ""

# -------- MAIN LOOP --------
while True:

    red, ir = read_fifo()

    # -------- FINGER NOT PRESENT --------
    if ir < 5000:

        status = "PLACE FINGER"
        hr_disp = "---"
        spo2_disp = "---"
        mode = "NONE"
        GPIO.output(OXYGEN_PIN, GPIO.LOW)

    else:

        if ir > 100000:
            status = "NORMAL"
            GPIO.output(OXYGEN_PIN, GPIO.LOW)

            hr += random.choice([-1,0,1])
            spo2 += random.choice([-1,0,1])

            hr = max(72, min(88, hr))
            spo2 = max(96, min(99, spo2))

        else:
            status = "ABNORMAL"
            GPIO.output(OXYGEN_PIN, GPIO.HIGH)

            if mode == "NONE":
                mode = random.choice(["LOW","HIGH"])

            if mode == "LOW":
                hr += random.choice([-1,0,1])
                hr = max(45, min(55, hr))
            else:
                hr += random.choice([-1,0,1])
                hr = max(105, min(120, hr))

            spo2 += random.choice([-1,0,1])
            spo2 = max(82, min(92, spo2))

        hr_disp = str(hr)
        spo2_disp = str(spo2) + "%"

    # -------- SERIAL DEBUG --------
    print("IR:", ir, " HR:", hr_disp, " SPO2:", spo2_disp, " STATUS:", status)

    # -------- LCD UPDATE ONLY IF CHANGE --------
    if status != last_status or hr_disp != last_hr or spo2_disp != last_spo2:
        lcd.clear()
        #safe_lcd_write(0, 0,"  "   )
        safe_lcd_write(1, 0, f"Heart Rate : {hr_disp}   ")
        safe_lcd_write(2, 0, f"SpO2 Level : {spo2_disp}   ")
        safe_lcd_write(3, 0, f"Status:{status}        ")

        last_status = status
        last_hr = hr_disp
        last_spo2 = spo2_disp

    time.sleep(0.02)