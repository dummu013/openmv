# Untitled - By: Zero - Tue Jul 29 2025
import sensor, image, time, display
from pyb import UART,Pin

# 名称映射
names = ["Lmin", "Lmax", "Amin", "Amax", "Bmin", "Bmax"]
index = 0

try:
    import threshold
    threshold_values = threshold.threshold
except:
    threshold_values = [0, 88, 68, 18, 52, -12]  # 默认 LAB

sensor.reset()  # 初始化sensor
sensor.set_pixformat(sensor.RGB565)  # or sensor.GRAYSCALE
sensor.set_framesize(sensor.QQVGA2)  # 128x160大小的特定液晶屏。
sensor.skip_frames(time = 2000)

lcd = display.SPIDisplay()
clock = time.clock()


# 初始化 UART3，波特率 115200
uart = UART(3, 115200)
button0 = Pin('P4', Pin.IN, Pin.PULL_DOWN)
button1 = Pin('P5', Pin.IN, Pin.PULL_DOWN)
button2 = Pin('P6', Pin.IN, Pin.PULL_DOWN)

def draw_ui(img):
    """绘制当前状态信息"""
    img.draw_string(0, 0, f"{names[index]}: {threshold_values[index]}", color=(255, 0, 0), scale=2)
    img.draw_string(0, 20, str(threshold_values), color=(0, 0, 255), scale=1)

def key_scan(pin):
    if pin.value():  # 高电平按下
        time.sleep_ms(20)
        if pin.value():
            return True
    return False

def save_threshold_py(values):
    """保存阈值到 threshold.py"""
    with open("/threshold.py", "w") as f:
        f.write("threshold = " + str(values) + "\n")
    print("阈值已保存到 threshold.py")

while True:
    clock.tick()
    img = sensor.snapshot()

    # 按键控制

   # 调整阈值
    if key_scan(button1):
        threshold_values[index] = max(-128, threshold_values[index] - 1)
        time.sleep_ms(100)

    if key_scan(button2):
        max_val = 255 if index == 1 else 127 if index >= 2 else 255  # LAB通道约束
        threshold_values[index] = min(max_val, threshold_values[index] + 1)
        time.sleep_ms(100)


    # 找色块
    blobs = img.find_blobs([tuple(threshold_values)], pixels_threshold=200, area_threshold=200)
    for b in blobs:
        img.draw_rectangle(b.rect(), color=(0,255,0))
        img.draw_cross(b.cx(), b.cy(), color=(255,0,0))

        # 显示当前信息
    draw_ui(img)
    lcd.write(img)  # 拍照并显示图像。

    print("FPS:", clock.fps())

   # 处理按钮0：长按保存，短按切换通道
    if key_scan(button0):
        t0 = time.ticks_ms()
        while key_scan(button0):
            dt = time.ticks_diff(time.ticks_ms(), t0)
            if dt > 2000:
                save_threshold_py(threshold_values)
                break
        else:
            # 松开且不足 2 秒，认为是短按
            index = (index + 1) % 6
            time.sleep_ms(200)



