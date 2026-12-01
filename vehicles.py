# vehicles.py — участники движения: Car, Truck (грузовой), Pedestrian, Tram
import random
import pygame

from config import (CENTER, WIDTH, HEIGHT, ROAD_W, H_ROAD_W, H_LANES, FOLLOW_GAP,
                    STOP_DIST, TRAM_GAP, TRAM_STOP_DIST, TRAM_LANE,
                    CAR_SPEED, TRAM_SPEED, PED_SPEED, PED_GAP,
                    CROSS_X, CROSS_Y, STOP_OFFSET,
                    TURN_LEFT_PROB, TURN_RIGHT_PROB, TRUCK_SPEED_K)

# Единичные векторы направлений (экранные координаты: y вниз)
DIR_VEC = {'N': (0, 1), 'S': (0, -1), 'W': (1, 0), 'E': (-1, 0)}
# Куда и в какую полосу поворачиваем: (направление, сторона) -> (новое направление, смещение полосы)
TURN_TARGET = {
    ('N', 'L'): ('W', +50), ('N', 'R'): ('E', -90),
    ('S', 'L'): ('E', -50), ('S', 'R'): ('W', +90),
    ('W', 'L'): ('S', +35), ('W', 'R'): ('N', -35),
    ('E', 'L'): ('N', -35), ('E', 'R'): ('S', +35),
}


# ---------- Машина ----------
class Car:
    def __init__(self, direction):
        self.dir = direction
        self.reaction = 0                # оставшиеся тики "раздумья"
        self.follow_gap = FOLLOW_GAP
        self.stop_dist = STOP_DIST
        self.violator = False            # проезжает ли на красный
        self.counted = False             # посчитан ли уже штраф за этот проезд
        self.may_violate = True          # может ли вообще стать нарушителем
        self.stage = 'pre'               # 'pre' — до поворота, 'post' — после
        self.lane_idx = 1                # 0 — левая полоса, 1 — правая
        self.length = 36  # длина легковой (для расчёта дистанций)
        self.is_truck = False
        if direction == 'N':
            self.x = CENTER[0] - ROAD_W // 4
            self.y = -20
            self.dx, self.dy = 0, CAR_SPEED
        elif direction == 'S':
            self.x = CENTER[0] + ROAD_W // 4
            self.y = HEIGHT + 20
            self.dx, self.dy = 0, -CAR_SPEED
        elif direction == 'W':
            self.lane_idx = random.choice([0, 1])
            self.x = -20
            # выбор из ДВУХ полос: 0 — левая (+50), 1 — правая (+90)
            self.y = CENTER[1] + H_LANES[self.lane_idx]
            self.dx, self.dy = CAR_SPEED, 0
        else:  # 'E'
            self.lane_idx = random.choice([0, 1])
            self.x = WIDTH + 20
            # верхняя половина: 0 — левая (-50), 1 — правая (-90)
            self.y = CENTER[1] - H_LANES[self.lane_idx]
            self.dx, self.dy = -CAR_SPEED, 0
        # поворот ТОЛЬКО с разрешённой полосы: налево — с левой, направо — с правой
        self.turn = None
        r = random.random()
        if self.lane_idx == 0 and r < TURN_LEFT_PROB:
            self.turn = 'L'
        elif self.lane_idx == 1 and r < TURN_RIGHT_PROB:
            self.turn = 'R'
        self.may_violate = (self.turn is None)   # поворачивающие не нарушают
        self.color = random.choice([(200, 50, 50), (50, 50, 200), (230, 200, 40), (240, 240, 240)])

    def move(self, can_go):
        self.x += self.dx
        self.y += self.dy
        # поворот по 2 сторонам квадрата: прямо до центра -> резкий поворот 90°
        if self.turn and self.stage == 'pre':
            passed = {'N': self.y >= CENTER[1], 'S': self.y <= CENTER[1],
                      'W': self.x >= CENTER[0], 'E': self.x <= CENTER[0]}[self.dir]
            if passed:
                new_dir, lane_off = TURN_TARGET[(self.dir, self.turn)]
                speed = (self.dx ** 2 + self.dy ** 2) ** 0.5
                self.dir = new_dir
                vx, vy = DIR_VEC[new_dir]
                self.dx, self.dy = vx * speed, vy * speed
                if new_dir in 'WE':          # горизонтальная дорога: фиксируем полосу по Y
                    self.y = CENTER[1] + lane_off
                else:                        # вертикальная: фиксируем полосу по X
                    self.x = CENTER[0] + lane_off
                self.stage = 'post'

    def draw(self, surf):
        w, h = (20, 36) if self.dir in 'NS' else (36, 20)
        pygame.draw.rect(surf, self.color, (self.x - w/2, self.y - h/2, w, h))
        if self.violator and self.counted:   # "!" — только после РЕАЛЬНОГО нарушения
            f = pygame.font.SysFont('arial', 26, bold=True)
            t = f.render('!', True, (255, 60, 60))
            surf.blit(t, (self.x - 5, self.y - h/2 - 30))

    def off_screen(self):
        return self.x < -60 or self.x > WIDTH + 60 or self.y < -60 or self.y > HEIGHT + 60

    def dist_to_stop(self):
        """Расстояние до стоп-линии ПЕРЕД переходом. Отрицательное — проехали."""
        if self.dir == 'N': return (CENTER[1] - CROSS_Y - STOP_OFFSET) - self.y
        if self.dir == 'S': return self.y - (CENTER[1] + CROSS_Y + STOP_OFFSET)
        if self.dir == 'W': return (CENTER[0] - CROSS_X - STOP_OFFSET) - self.x
        if self.dir == 'E': return self.x - (CENTER[0] + CROSS_X + STOP_OFFSET)


# ---------- Грузовик ----------
class Truck(Car):
    def __init__(self, direction):
        super().__init__(direction)
        self.color = (105, 105, 115)         # серый
        self.dx *= TRUCK_SPEED_K             # медленнее легковых на 10%
        self.dy *= TRUCK_SPEED_K
        self.follow_gap = int(FOLLOW_GAP * 1.3)   # длиннее — держим дистанцию больше
        self.length = 54  # в 1.5 раза длиннее легковой
        self.is_truck = True

    def draw(self, surf):
        # в 1.5 раза длиннее (54) и чуть шире (24) легковых
        w, h = (24, 54) if self.dir in 'NS' else (54, 24)
        pygame.draw.rect(surf, self.color, (self.x - w/2, self.y - h/2, w, h))
        # кабина — тёмный конец по ходу движения
        if self.dir in 'NS':
            pygame.draw.rect(surf, (60, 60, 70), (self.x - w/2, self.y + h/2 - 12, w, 12))
        else:
            pygame.draw.rect(surf, (60, 60, 70), (self.x + w/2 - 12, self.y - h/2, 12, h))


# ---------- Пешеход ----------
class Pedestrian:
    def __init__(self):
        if random.random() < 0.5:
            self.x = CENTER[0] + random.choice([-1, 1]) * CROSS_X
            side = random.choice([-1, 1])
            self.y = CENTER[1] + side * (H_ROAD_W // 2 + 30)
            self.dx, self.dy = 0, -PED_SPEED * side
        else:
            self.y = CENTER[1] + random.choice([-1, 1]) * CROSS_Y
            side = random.choice([-1, 1])
            self.x = CENTER[0] + side * (ROAD_W // 2 + 30)
            self.dx, self.dy = -PED_SPEED * side, 0
        self.pos = [self.x, self.y]
        # ключ очереди: (ось движения, линия перехода, направление)
        if self.dx == 0:
            self.qkey = ('v', int(self.x), 1 if self.dy > 0 else -1)
        else:
            self.qkey = ('h', int(self.y), 1 if self.dx > 0 else -1)

    def can_walk(self, light):
        if self.dx == 0:
            return light.state == 'GREEN_NS'
        else:
            return light.state == 'GREEN_EW'

    def dist_to_road(self):
        if self.dy < 0: return self.pos[1] - (CENTER[1] + H_ROAD_W // 2)
        if self.dy > 0: return (CENTER[1] - H_ROAD_W // 2) - self.pos[1]
        if self.dx < 0: return self.pos[0] - (CENTER[0] + ROAD_W // 2)
        if self.dx > 0: return (CENTER[0] - ROAD_W // 2) - self.pos[0]

    def on_crosswalk_zone(self):
        return self.dist_to_road() < 0

    def queue_ahead(self, peds):
        """Есть ли пешеход МОЕЙ очереди ближе PED_GAP впереди?"""
        for p in peds:
            if p is self or p.qkey != self.qkey:
                continue
            if self.dy > 0 and abs(p.pos[0] - self.pos[0]) < 6 \
               and 0 < p.pos[1] - self.pos[1] < PED_GAP:
                return True
            if self.dy < 0 and abs(p.pos[0] - self.pos[0]) < 6 \
               and 0 < self.pos[1] - p.pos[1] < PED_GAP:
                return True
            if self.dx > 0 and abs(p.pos[1] - self.pos[1]) < 6 \
               and 0 < p.pos[0] - self.pos[0] < PED_GAP:
                return True
            if self.dx < 0 and abs(p.pos[1] - self.pos[1]) < 6 \
               and 0 < self.pos[0] - p.pos[0] < PED_GAP:
                return True
        return False

    def update(self, can_walk, peds):
        d = self.dist_to_road()
        on_road = d < 0
        near_curb = d <= PED_SPEED
        if (can_walk or on_road or not near_curb) and not self.queue_ahead(peds):
            self.pos[0] += self.dx
            self.pos[1] += self.dy

    def draw(self, surf):
        pygame.draw.circle(surf, (255, 200, 150), (int(self.pos[0]), int(self.pos[1])), 7)
        pygame.draw.circle(surf, (30, 30, 30), (int(self.pos[0]), int(self.pos[1]) - 3), 3)

    def off_screen(self):
        return (-30 > self.pos[0] or self.pos[0] > WIDTH + 30
                or -30 > self.pos[1] or self.pos[1] > HEIGHT + 30)


# ---------- Трамвай ----------
class Tram(Car):
    def __init__(self, direction):
        super().__init__(direction)          # только 'W' или 'E'
        self.color = (180, 60, 60)
        self.follow_gap = TRAM_GAP
        self.stop_dist = TRAM_STOP_DIST
        self.may_violate = False  # трамваи не нарушают
        self.turn = None  # трамваи не поворачивают
        self.stage = 'post'  # логика поворота им отключена
        self.y = CENTER[1] + (TRAM_LANE if direction == 'W' else -TRAM_LANE)
        self.dy = 0
        self.dx *= TRAM_SPEED / CAR_SPEED

    def draw(self, surf):
        pygame.draw.rect(surf, self.color, (self.x - 45, self.y - 12, 90, 24))
        pygame.draw.rect(surf, (240, 240, 240), (self.x - 42, self.y - 9, 84, 18))