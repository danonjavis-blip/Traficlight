# render.py — отрисовка статичной сцены: перекрёсток, разметка, вафельница
import pygame

from config import (WIDTH, HEIGHT, CENTER, ROAD_W, H_ROAD_W, TRAM_LANE,
                    CROSS_X, CROSS_Y, STOP_OFFSET)


def draw_intersection(surf):
    surf.fill((60, 140, 60))
    road = (70, 70, 70)
    pygame.draw.rect(surf, road, (0, CENTER[1] - H_ROAD_W//2, WIDTH, H_ROAD_W))
    pygame.draw.rect(surf, road, (CENTER[0] - ROAD_W//2, 0, ROAD_W, HEIGHT))

    # разметка центральной линии между трамвайными путями
    for x in range(0, WIDTH, 40):
        if abs(x - CENTER[0]) > ROAD_W//2 + 20:
            pygame.draw.line(surf, (230, 230, 230), (x, CENTER[1]), (x + 20, CENTER[1]), 2)
    # разделительные линии между двумя полосами каждого направления
    for dy in (-70, 70):
        for x in range(0, WIDTH, 40):
            if abs(x - CENTER[0]) > ROAD_W//2 + 20:
                pygame.draw.line(surf, (230, 230, 230), (x, CENTER[1] + dy), (x + 20, CENTER[1] + dy), 2)
    # разметка вертикальной дороги
    for y in range(0, HEIGHT, 40):
        if abs(y - CENTER[1]) > H_ROAD_W//2 + 20:
            pygame.draw.line(surf, (230, 230, 230), (CENTER[0], y), (CENTER[0], y + 20), 2)

    # пешеходные переходы
    for sx in (-1, 1):
        cx = CENTER[0] + sx * CROSS_X
        for k in range(-H_ROAD_W // 2 + 5, H_ROAD_W // 2 - 5, 15):
            pygame.draw.rect(surf, (240, 240, 240), (cx - 4, CENTER[1] + k, 8, 8))
    for sy in (-1, 1):
        cy = CENTER[1] + sy * CROSS_Y
        for k in range(-ROAD_W // 2 + 5, ROAD_W // 2 - 5, 15):
            pygame.draw.rect(surf, (240, 240, 240), (CENTER[0] + k, cy - 4, 8, 8))

    # трамвайные пути
    for dy in (-TRAM_LANE, TRAM_LANE):
        pygame.draw.line(surf, (150, 150, 150), (0, CENTER[1] + dy), (WIDTH, CENTER[1] + dy), 2)

    # ---------- ВАФЕЛЬНИЦА (жёлтая сетка на пересечении дорог) ----------
    yellow = (235, 200, 40)
    bx0 = CENTER[0] - ROAD_W // 2     # левый край сетки
    by0 = CENTER[1] - H_ROAD_W // 2   # верхний край
    bx1 = CENTER[0] + ROAD_W // 2     # правый край
    by1 = CENTER[1] + H_ROAD_W // 2   # нижний край

    def cross(x0, y0, x1, y1):        # "X" из двух диагоналей в прямоугольнике
        pygame.draw.line(surf, yellow, (x0, y0), (x1, y1), 2)
        pygame.draw.line(surf, yellow, (x0, y1), (x1, y0), 2)

    cross(bx0, by0, CENTER[0], CENTER[1])   # X в левом-верхнем квадрате
    cross(CENTER[0], by0, bx1, CENTER[1])   # X в правом-верхнем
    cross(bx0, CENTER[1], CENTER[0], by1)   # X в левом-нижнем
    cross(CENTER[0], CENTER[1], bx1, by1)   # X в правом-нижнем
    pygame.draw.rect(surf, yellow, (bx0, by0, ROAD_W, H_ROAD_W), 3)  # жёлтый периметр

    # стоп-линии ПЕРЕД переходами
    line = (240, 240, 240)
    pygame.draw.line(surf, line, (CENTER[0] - CROSS_X - STOP_OFFSET, CENTER[1] - H_ROAD_W//2),
                                  (CENTER[0] - CROSS_X - STOP_OFFSET, CENTER[1] - TRAM_LANE - 14), 3)
    pygame.draw.line(surf, line, (CENTER[0] + CROSS_X + STOP_OFFSET, CENTER[1] + TRAM_LANE + 14),
                                  (CENTER[0] + CROSS_X + STOP_OFFSET, CENTER[1] + H_ROAD_W//2), 3)
    pygame.draw.line(surf, line, (CENTER[0] - ROAD_W//2, CENTER[1] - CROSS_Y - STOP_OFFSET),
                                  (CENTER[0] - TRAM_LANE - 14, CENTER[1] - CROSS_Y - STOP_OFFSET), 3)
    pygame.draw.line(surf, line, (CENTER[0] + TRAM_LANE + 14, CENTER[1] + CROSS_Y + STOP_OFFSET),
                                  (CENTER[0] + ROAD_W//2, CENTER[1] + CROSS_Y + STOP_OFFSET), 3)