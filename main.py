# main.py — точка входа: главный цикл игры, спавн, движение, счётчики, отчёты
import random
import pygame

import fines
from config import (WIDTH, HEIGHT, FPS, CAR_SPAWN_PROB, PEDESTRIAN_PROB,
                    TRAM_SPAWN_PROB, PED_QUEUE_MAX, VIOL_TICK_PROB,
                    REACTION_TICKS, TRUCK_SHARE)
from schedule import Schedule, PED_GREEN_TICKS
from vehicles import Car, Truck, Pedestrian, Tram
from traffic_light import TrafficLight
from logic import (ahead_gap, lane_clear_to_line, ped_ahead, collision_risk,
                   main_road_clear, oncoming_near)
from render import draw_intersection


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Traffic Simulation")
    clock = pygame.time.Clock()

    cars, peds, trams = [], [], []
    schedule = Schedule(start_hour=6, start_minute=30)  # начало симуляции
    light = TrafficLight()
    light.set_params(schedule.params)

    fines_cnt = 0                            # СЧЁТЧИК ШТРАФОВ (проезды на красный)
    fines_today = 0                          # нарушений с полуночи (для отчёта)
    expected_today = 0.0                     # накопленный расчёт штрафов за сегодня
    last_hour = int(schedule.minutes) // 60  # текущий час для учёта потоков
    hour_flow = {d: 0 for d in 'NSWE'}       # машин за текущий час, по направлениям
    flow_by_hour = {}                        # {час: {направление: число машин}}
    ped_phase = 0                            # ночной пешеходный переход: остаток тиков
    time_input = ""                          # буфер ввода времени
    time_scale = 1  # скорость времени: 1 = обычная, 2 = удвоенная
    font = pygame.font.SysFont('arial', 22)
    running = True
    while running:
        is_night = (schedule.mode == 'night')     # нерегулируемый режим?

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                running = False
            elif e.type == pygame.KEYDOWN:
                if e.unicode.isdigit() and len(time_input) < 4:
                    time_input += e.unicode  # набираем цифры ЧЧММ
                elif e.key == pygame.K_BACKSPACE:
                    time_input = time_input[:-1]
                elif e.key == pygame.K_RETURN and time_input:
                    if len(time_input) <= 2:      # "6" -> 06:00, "17" -> 17:00
                        hh, mm = int(time_input), 0
                    elif len(time_input) == 3:    # "630" -> 06:30
                        hh, mm = int(time_input[0]), int(time_input[1:])
                    else:                         # "0630" -> 06:30
                        hh, mm = int(time_input[:2]), int(time_input[2:])
                    schedule.set_time(hh, mm)
                    light.set_params(schedule.params)  # сразу применить режим
                    time_input = ""
                elif e.key in (pygame.K_q, pygame.K_w) and is_night and ped_phase == 0:
                    ped_phase = PED_GREEN_TICKS    # пешеходный переход по кнопке
                elif e.key == pygame.K_s:
                    time_scale = 1 if time_scale == 2 else 2  # S: 1x <-> 2x
        if not is_night:
            light.update()                       # ночью цикл светофора заморожен
            ped_phase = 0                        # днём пешеходной фазы не бывает
        mode_changed = False
        for _ in range(time_scale):  # при 2x время идёт вдвое быстрее
            mode_changed = schedule.update() or mode_changed
        if mode_changed:  # режим сменился?
            light.set_params(schedule.params)  # применяем параметры нового режима
        if ped_phase > 0:
            ped_phase -= 1

        # --- смена часа: архивируем поток и считаем ожидаемые штрафы ---
        cur_hour = int(schedule.minutes) // 60
        if cur_hour != last_hour:                        # начался новый час
            flow_by_hour[last_hour] = dict(hour_flow)    # архивируем прошедший час
            expected_today += fines.hour_rows(flow_by_hour[last_hour], last_hour)[0]
            hour_flow = {d: 0 for d in 'NSWE'}
            if cur_hour == 0:                          # полночь — сутки кончились
                fines.write_report(flow_by_hour, fines_today)
                flow_by_hour = {}
                fines_today = 0
                expected_today = 0.0
            last_hour = cur_hour

        # --- спавн (интенсивность зависит от режима) ---
        mult = schedule.params
        for d in 'NSWE':
            if random.random() < CAR_SPAWN_PROB * mult['car_mult']:
                cls = Truck if random.random() < TRUCK_SHARE else Car  # 8% — грузовые
                new = cls(d)
                if ahead_gap(new, cars) > new.follow_gap:
                    cars.append(new)
                    hour_flow[d] += 1               # +1 машина в поток направления
        if random.random() < PEDESTRIAN_PROB * mult['ped_mult']:
            cand = Pedestrian()
            # не спавним, если в этой очереди уже максимум пешеходов
            if sum(1 for p in peds if p.qkey == cand.qkey) < PED_QUEUE_MAX:
                peds.append(cand)
        if random.random() < TRAM_SPAWN_PROB * mult['tram_mult']:
            new = Tram(random.choice('WE'))      # ночью tram_mult=0 — не спавнится
            if ahead_gap(new, trams) > new.follow_gap:
                trams.append(new)

        # --- движение ---
        vehicles = cars + trams
        if is_night:                             # ночью нарушений не бывает
            for c in vehicles:
                c.violator = False
            violators = []
        else:
            violators = [v for v in vehicles if v.violator]   # список нарушителей
        for c in vehicles:
            d = c.dist_to_stop()
            gap = ahead_gap(c, vehicles)
            if gap < c.follow_gap:               # вплотную к машине впереди — стоим
                c.reaction = REACTION_TICKS
                continue
            if c.reaction > 0:                   # впереди освободилось — "думаем"
                c.reaction -= 1
                continue
            if is_night:
                # ===== НОЧНОЙ НЕРЕГУЛИРУЕМЫЙ РЕЖИМ =====
                at_line = 0 <= d <= c.stop_dist
                if ped_phase > 0:
                    # пешеходная фаза: красный для ВСЕХ машин
                    if not at_line:
                        c.move(True)             # вне линии — доезжаем, у линии — ждём
                    continue
                if c.dir in 'WE':
                    # левый поворот: ждём встречку, пока не въехали на перекрёсток
                    if (c.turn != 'L' or c.dist_to_stop() < 0
                            or not oncoming_near(c, vehicles)):
                        c.move(True)
                    continue
                # второстепенная (вертикальная): уступаем главной
                if at_line:
                    # у линии решаем: зелёный, нет пешеходов, не мешает нарушитель,
                    # а поворачивающая налево ждёт встречный поток
                    yield_left = (c.turn == 'L' and oncoming_near(c, vehicles))
                    if (light.can_go(c.dir) and not ped_ahead(c, peds) and not risk
                            and not yield_left):
                        c.move(True)
                continue
            # ===== ДНЕВНОЙ РЕЖИМ (обычный цикл) =====
            # --- СТАНОВЛЕНИЕ нарушителем: честная машина, способная проехать
            #     на красный (полоса свободна до стоп-линии, линия ещё впереди) ---
            if (c.may_violate and not c.violator
                    and d > 0                       # стоп-линия ещё впереди
                    and not light.can_go(c.dir)     # горит красный или жёлтый
                    and lane_clear_to_line(c, vehicles)
                    and random.random() < VIOL_TICK_PROB * mult['viol_mult']):
                c.violator = True
            if c.violator:
                # НАРУШИТЕЛЬ: свет игнорирует, но пешеходов не давит
                # и ждёт, если впереди машина (проверено выше через gap)
                if not ped_ahead(c, peds):
                    c.move(True)
                # штраф: только один раз, когда пересекает стоп-линию на красный/жёлтый
                if (not c.counted) and (not light.can_go(c.dir)) and c.dist_to_stop() < 0:
                    fines_cnt += 1
                    fines_today += 1             # для суточного отчёта
                    c.counted = True             # теперь над машиной появится "!"
                continue
            # --- честная машина ---
            risk = collision_risk(c, violators)  # есть ли нарушитель на моём пути?
            d_now = c.dist_to_stop()
            at_line = 0 <= d_now <= c.stop_dist
            # поворот налево: уступаем встречку, пока НЕ въехали на перекрёсток
            yield_left = (c.turn == 'L' and d_now > 0 and oncoming_near(c, vehicles))
            if at_line:
                if (light.can_go(c.dir) and not ped_ahead(c, peds)
                        and not risk and not yield_left):
                    c.move(True)
            else:
                if not risk and not yield_left:
                    c.move(True)

        for p in peds:
            # ночью ходят только во время пешеходной фазы, днём — по светофору
            can_walk = (ped_phase > 0) if is_night else p.can_walk(light)
            p.update(can_walk, peds)

        cars = [c for c in cars if not c.off_screen()]
        peds = [p for p in peds if not p.off_screen()]
        trams = [t for t in trams if not t.off_screen()]

        # --- отрисовка ---
        draw_intersection(screen)
        light.draw(screen, night=is_night, ped_red=(ped_phase > 0))
        for c in cars:
            c.draw(screen)
        for t in trams:
            t.draw(screen)
        for p in peds:
            p.draw(screen)
        if time_input:
            clock_txt = f"Время: {time_input}   (Enter — применить, Backspace — стереть)"
        else:
            scale_txt = f"  [x{time_scale}]" if time_scale > 1 else ""
            clock_txt = f"{schedule.clock()}{scale_txt}   {schedule.params['name']}   " \
                        f"(введите ЧЧММ и нажмите Enter)"
        txt = font.render(clock_txt, True, (255, 255, 255))
        screen.blit(txt, (10, 10))
        # счётчик штрафов — строкой ниже времени
        fines_txt = font.render(f"Штрафов за проезд на красный: {fines_cnt}",
                                True, (255, 220, 100))
        screen.blit(fines_txt, (10, 40))
        # ожидаемое число штрафов по формуле — строкой ниже
        exp_txt = font.render(f"Ожидаемо штрафов сегодня (расчёт): {expected_today:.1f}",
                              True, (200, 255, 200))
        screen.blit(exp_txt, (10, 70))
        # ночная подсказка / обратный отсчёт пешеходной фазы
        if is_night:
            if ped_phase > 0:
                night_txt = f"Пешеходный переход: осталось {ped_phase // FPS + 1} с"
            else:
                night_txt = "Ночь: нажмите Q или W — включить пешеходный переход"
            nt = font.render(night_txt, True, (180, 210, 255))
            screen.blit(nt, (10, 100))
        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()


if __name__ == '__main__':
    main()