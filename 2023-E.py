import sensor, image, time, math
from pyb import UART

sensor.reset()  # Reset and initialize the sensor.
sensor.set_pixformat(sensor.RGB565)  # Set pixel format to RGB565 (or GRAYSCALE)
sensor.set_framesize(sensor.QVGA)  # Set frame size to QVGA (320x240)
sensor.skip_frames(time=2000)  # Wait for settings take effect.
clock = time.clock()  # Create a clock object to track the FPS.

uart = UART(3, 115200, timeout_char=1000)
black_threshold = [(0, 32, -27, 20, -21, 34)]#胶带
red_threshold =(1, 61, 16, 111, -1, 55)
red_threshold1 = (86, 65, 15, 38, -5, 19)
board_roi = (1,34,251,200)
Flag = 0
x=0
y=0
w=0
h=0
corners = []
a1_list = []
a2_list = []
a3_list = []
a4_list = []
offset = 6  # 向内偏移 6 像素，你可以调整这个值

def draw_line(img, x0, y0, x1, y1, step=1):
    """计算两点组成的线段中每个点的坐标，可以优化只计算1/6，1/2，5/6几个点（为了绘制线所以全计算了）"""
    points = []
    if x0 == x1:
        for y in range(min(y0, y1), max(y0, y1)+1):
            points.append((x0, y))
    elif y0 == y1:
        for x in range(min(x0, x1), max(x0, x1)+1):
            points.append((x, y0))
    else:
        dx = abs(x1 - x0)
        dy = abs(y1 - y0)
        if dx > dy :
            k = (y1 - y0) / (x1 - x0)
            b = y0 - k * x0
            if x0 > x1:
                for x in range(x1, x0+1, step):
                    y = int(k * x + b)
                    points.append((x, y))
            elif x0 < x1:
                for x in range(x0, x1+1, step):
                    y = int(k * x + b)
                    points.append((x, y))
#            points = sorted(points, key=lambda point: point[0])
        else:
            k = (x1 - x0) / (y1 - y0)
            b = x0 - k * y0
            if y0 > y1:
                for y in range(y1, y0+1, step):
                    x = int(k * y + b)
                    points.append((x, y))
            elif y0 < y1:
                for y in range(y0, y1+1, step):
                    x = int(k * y + b)
                    points.append((x, y))
#            points = sorted(points, key=lambda point: point[1])
    for point in points:
        img.set_pixel(point[0], point[1], (255, 0, 255))
    return points

def find_rect(imgs):
    global corners, a1_list, a2_list, a3_list, a4_list, Flag, x, y, w, h, board_roi # 声明全局变量
    if Flag == 0:
        binary = imgs.binary(black_threshold)
        binary = binary.close(3)  # 去噪
        rects = binary.find_rects(roi=board_roi,threshold=10000)

        if rects:
            # 计算每个矩形的面积，并找出最大的
            max_rect = max(rects, key=lambda r: r.w() * r.h())
            # 可选：画出最大矩形
            (x, y, w, h) = max_rect.rect()
            # 获取四个角点
            corners = max_rect.corners()
            inner_corners = shrink_corners_by_normals(corners, offset)
            q2, q1, q0, q3 = inner_corners

            # 画中间矩形
            img.draw_line(q0[0], q0[1], q1[0], q1[1], color=(255, 0, 0))
            img.draw_line(q1[0], q1[1], q2[0], q2[1], color=(255, 0, 0))
            img.draw_line(q2[0], q2[1], q3[0], q3[1], color=(255, 0, 0))
            img.draw_line(q3[0], q3[1], q0[0], q0[1], color=(255, 0, 0))
            data = "A,{},{},{},{},{},{},{},{}\r\n".format(
                q0[0], q0[1], q1[0], q1[1], q2[0], q2[1], q3[0], q3[1]
            )
            uart.write(data)
            print(data)
           # Flag = 1

def unit_vector(vx, vy):
    length = math.sqrt(vx**2 + vy**2)
    return (vx / length, vy / length) if length != 0 else (0, 0)

def normal_vector(vx, vy):
    # 顺时针方向时，法向量向内是 (vy, -vx)
    return unit_vector(vy, -vx)

def offset_point(px, py, nx, ny, dist):
    return (int(px + nx * dist), int(py + ny * dist))

def shrink_corners_by_normals(corners, offset):
    new_corners = []
    for i in range(4):
        p_curr = corners[i]
        p_prev = corners[(i - 1) % 4]
        p_next = corners[(i + 1) % 4]

        # 边向量
        vx1, vy1 = p_curr[0] - p_prev[0], p_curr[1] - p_prev[1]
        vx2, vy2 = p_next[0] - p_curr[0], p_next[1] - p_curr[1]

        # 法向量
        n1x, n1y = normal_vector(vx1, vy1)
        n2x, n2y = normal_vector(vx2, vy2)

        # 平均法向量
        nx, ny = unit_vector(n1x + n2x, n1y + n2y)

        # 缩进
        new_p = offset_point(p_curr[0], p_curr[1], nx, ny, offset)
        new_corners.append(new_p)
    return new_corners

def find_max(blobs):
    max_size=0
    for blob in blobs:
        if blob[2]*blob[3] > max_size:
            max_blob=blob
            max_size = blob[2]*blob[3]
    return max_blob

while True:
    img = sensor.snapshot()
    imgs = img.copy()
    find_rect(imgs)
    board_roi = (x-20, y-20, w+40, h+40)
    red_blobs = img.find_blobs([red_threshold,red_threshold1],roi=board_roi,area_threshold=10)
    if red_blobs:
        max_blob = find_max(red_blobs)
        if max_blob:
            img.draw_cross(max_blob[5], max_blob[6])
            data = "B,{},{}\r\n".format(
                max_blob[5], max_blob[6]
            )
            uart.write(data)
            print(data)

    img.draw_rectangle(board_roi, color=(255, 255, 0))

