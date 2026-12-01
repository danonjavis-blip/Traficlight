# traffic_light.py — светофор: дневной шестифазный цикл и ночной мигающий жёлтый
import pygame

from config import CENTER, ROAD_W, H_ROAD_W, GREEN_NS, GREEN_EW, YELLOW


# ---------- Светофор ----------
class TrafficLight:
    """Цикл: GREEN_NS -> YELLOW_NS -> RED_YELLOW_EW -> GREEN_EW -> YELLOW_EW -> RED_YELLOW_NS -> ...
    Когда одно направление красное, другому горит желтый, затем зеленый.
    Ночью цикл заморожен — горит только мигающий жёлтый (нерегулируемый режим)."""
    def __init__(self):
        self.state = 'GREEN_NS'
        self.green_ns = GREEN_NS  # длительности теперь хранит сам светофор
        self.green_ew = GREEN_EW
        self.yellow = YELLOW
        self.timer = self.green_ns

    def set_params(self, p):
        """Принять параметры режима из расписания (применяются со следующей фазы)."""
        self.green_ns = p['green_ns']
        self.green_ew = p['green_ew']
        self.yellow = p['yellow']

    def update(self):
        self.timer -= 1
        if self.timer <= 0:
            if self.state == 'GREEN_NS':
                self.state = 'YELLOW_NS'; self.timer = self.yellow
            elif self.state == 'YELLOW_NS':
                self.state = 'RED_YELLOW_EW'; self.timer = self.yellow
            elif self.state == 'RED_YELLOW_EW':
                self.state = 'GREEN_EW'; self.timer = self.green_ew
            elif self.state == 'GREEN_EW':
                self.state = 'YELLOW_EW'; self.timer = self.yellow
            elif self.state == 'YELLOW_EW':
                self.state = 'RED_YELLOW_NS'; self.timer = self.yellow
            else:  # RED_YELLOW_NS
                self.state = 'GREEN_NS'; self.timer = self.green_ns

    def can_go(self, direction):
        # ехать можно только на зеленый
        ns = direction in 'NS'
        return (ns and self.state == 'GREEN_NS') or (not ns and self.state == 'GREEN_EW')

    def draw(self, surf, night=False, ped_red=False):
        """night=True — нерегулируемый режим: на обоих глазках мигает жёлтый.
        ped_red=True — идёт ночной пешеходный переход: на обоих глазках
        горит сплошной красный (машины ждут, пока пешеходы переходят)."""
        positions = [(CENTER[0] - ROAD_W // 2 - 25, CENTER[1] - H_ROAD_W // 2 - 60),
                     (CENTER[0] + ROAD_W // 2 + 5, CENTER[1] + H_ROAD_W // 2 + 20)]
        if night:
            # мигание с периодом 1 секунда (0.5 с горит — 0.5 с нет)
            on = (pygame.time.get_ticks() // 500) % 2 == 0
            dim = (60, 60, 60)
            for x, y in positions:
                pygame.draw.rect(surf, (40, 40, 40), (x, y, 20, 55))  # 1. корпус — всегда
                if ped_red:
                    # ПЕШЕХОДНАЯ ФАЗА: горит ТОЛЬКО красный
                    pygame.draw.circle(surf, (220, 0, 0), (x + 10, y + 12), 7)  # 2. красный — яркий
                    pygame.draw.circle(surf, dim, (x + 10, y + 28), 7)  # 3. жёлтый — потушен
                    pygame.draw.circle(surf, dim, (x + 10, y + 44), 7)  # 4. зелёный — потушен
                else:
                    # ОБЫЧНАЯ НОЧЬ: мигает ТОЛЬКО жёлтый
                    pygame.draw.circle(surf, dim, (x + 10, y + 12), 7)  # 2. красный — потушен
                    pygame.draw.circle(surf, (255, 200, 0) if on else dim, (x + 10, y + 28), 7)  # 3. жёлтый мигает
                    pygame.draw.circle(surf, dim, (x + 10, y + 44), 7)  # 4. зелёный — потушен
            return
        for i, (x, y) in enumerate(positions):
            ns = (i == 0)
            if self.state == 'GREEN_NS':
                lamp = 'green' if ns else 'red'
            elif self.state == 'YELLOW_NS':
                lamp = 'yellow' if ns else 'red'
            elif self.state == 'RED_YELLOW_EW':
                lamp = 'red' if ns else 'yellow'
            elif self.state == 'GREEN_EW':
                lamp = 'red' if ns else 'green'
            elif self.state == 'YELLOW_EW':
                lamp = 'red' if ns else 'yellow'
            else:  # RED_YELLOW_NS
                lamp = 'yellow' if ns else 'red'
            pygame.draw.rect(surf, (40, 40, 40), (x, y, 20, 55))
            dim = (60, 60, 60)
            pygame.draw.circle(surf, (220, 0, 0) if lamp == 'red' else dim, (x + 10, y + 12), 7)
            pygame.draw.circle(surf, (255, 200, 0) if lamp == 'yellow' else dim, (x + 10, y + 28), 7)
            pygame.draw.circle(surf, (0, 220, 0) if lamp == 'green' else dim, (x + 10, y + 44), 7)