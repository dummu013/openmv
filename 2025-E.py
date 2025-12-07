# Gray Threshold Max Adjust Only - 简化只调节灰度最大阈值 Lmax

import sensor, image, time, display
from pyb import UART, Pin, Timer

try:
    import threshold
    threshold_values = threshold.threshold  # 读取保存的阈值
except:
    threshold_values = [0, 69]  # 默认：Lmin=0, Lmax=127

sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QVGA)
sensor.skip_frames(time=500)
# 调节曝光和增益，适配环境，非常重要，而且非常有用，让画面可以看到清晰的矩形框
sensor.set_auto_exposure(False, exposure_us=40000)
sensor.set_auto_gain(False, gain_db=10)
sensor.skip_frames(time=500)

lcd = display.SPIDisplay()
clock = time.clock()

# 按键初始化
button_save = Pin('P3', Pin.IN, Pin.PULL_DOWN)
button_dec  = Pin('P9', Pin.IN, Pin.PULL_DOWN)
button_inc  = Pin('P6', Pin.IN, Pin.PULL_DOWN)

CENTER_X = 116
CENTER_Y = 62

p_dir_motor1 = Pin('P0', Pin.OUT_PP) #步进电机1方向引脚
p_dir_motor1.high()

p_dir_motor2 = Pin('P1', Pin.OUT_PP) #步进电机2方向引脚
p_dir_motor2.high()

tim = Timer(2, freq=250)
p_pwm_motor1 = tim.channel(3, Timer.PWM, pin=Pin('P4')) #步进电机1脉冲引脚
p_pwm_motor1.pulse_width_percent(0)


p_pwm_motor2 = tim.channel(4, Timer.PWM, pin=Pin('P5')) #步进电机2脉冲引脚
p_pwm_motor2.pulse_width_percent(0)

laser = Pin('P6', Pin.OUT_PP) #设置激光笔引脚
laser.high()

def motor1_speed(speed):
    if speed >= 0:
        p_dir_motor1.high()
    else:
        p_dir_motor1.low()
    time.sleep_ms(5)
    print(speed)
    p_pwm_motor1.pulse_width_percent(abs(speed))

def motor2_speed(speed):
    if speed >= 0:
        p_dir_motor2.high()
    else:
        p_dir_motor2.low()
    time.sleep_ms(5)
    print(speed)
    p_pwm_motor2.pulse_width_percent(abs(speed))

# 保存到 threshold.py 文件
def save_threshold_py(values):
    with open("/threshold.py", "w") as f:
        f.write("threshold = " + str(values) + "\n")
    print("阈值已保存到 threshold.py")

# 防抖按键读取
def key_scan(pin):
    if pin.value():
        time.sleep_ms(20)
        if pin.value():
            return True
    return False

# 主循环
while True:
    clock.tick()
    img = sensor.snapshot().binary([tuple(threshold_values)])
    rect = None
    rect_max_mag = 0
    # 减少 Lmax
    if key_scan(button_dec):
        threshold_values[1] = max(0, threshold_values[1] - 1)
        time.sleep_ms(100)

    # 增加 Lmax
    if key_scan(button_inc):
        threshold_values[1] = min(255, threshold_values[1] + 1)
        time.sleep_ms(100)

    # 画出当前阈值状态

    for r in img.find_rects(threshold=10000):
            if r.w() < 30 or r.h() < 30:
                continue
            if r.magnitude() < rect_max_mag:
                continue
            rect = r
            rect_max_mag = r.magnitude()

    if not rect:
            print("no rect")
            motor1_speed(0)
            motor2_speed(0)
            continue

    cx = rect.x() + rect.w()/2
    cy = rect.y() + rect.h()/2
    # 计算偏差的像素
    dx = cx - CENTER_X
    dy = cy - CENTER_Y

        # 通过偏差控制电机速度，P为追踪的参数，P越大，追踪越快，容易抖动
    P = 0.1
    motor1_speed(-int(dx*P))
    motor2_speed(int(dy*P))

    img.draw_rectangle(rect.rect(), color=(255, 0, 0))

    for p in rect.corners():
        img.draw_circle(p[0], p[1], 5, color=(0, 255, 0))

    img.draw_string(0, 0, f" {threshold_values[1]}", color=(255,0,0), scale=2)
    img.draw_string(0, 20, str(threshold_values), color=(255,0,0), scale=1)

    lcd.write(img)


    # 长按保存 Lmax
    if key_scan(button_save):
        t0 = time.ticks_ms()
        while key_scan(button_save):
            if time.ticks_diff(time.ticks_ms(), t0) > 2000:
                save_threshold_py(threshold_values)
                break

    print("FPS:", clock.fps())
