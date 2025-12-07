from pyb import udelay
class Stepper:
    def __init__(self, step_pin, dir_pin, step_time=200):
        #初始化
        self.stp = step_pin
        self.dir = dir_pin

        self.stp.init(Pin.OUT_PP)
        self.dir.init(Pin.OUT_PP)

        self.step_time = step_time # us
        self.steps_per_rev = 6400
        self.current_position = 0

    def steps(self, step_count=1):
        #驱动电机走几步
        self.dir.value(0 if step_count > 0 else 1)
        for i in range(abs(step_count)):
            self.stp.value(1)
            udelay(self.step_time)
            self.stp.value(0)
            udelay(self.step_time)
        self.current_position += step_count

    def rel_angle(self, angle):
        #驱动电机旋转相应的角度(相对角度控制)
        steps = int(angle / 360 * self.steps_per_rev)
        self.steps(steps)
    def abs_angle(self, angle):
        #驱动电机旋转到相应的位置(绝对角度控制)
        steps = int(angle / 360 * self.steps_per_rev)
        steps -= self.current_position % self.steps_per_rev
        self.steps(steps)

