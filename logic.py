# logic.py — "мозги" симуляции: дистанции, проверки пропуска и риска столкновения
from config import CAR_SPEED, VIOL_YIELD_DIST, CENTER
from schedule import NIGHT_GAP
from config import CAR_SPEED, VIOL_YIELD_DIST, CENTER, ROAD_W, H_ROAD_W, YIELD_DIST, TRUCK_EXTRA


# ---------- Дистанция до транспорта впереди (только СВОЯ полоса) ----------
def ahead_gap(c, vehicles):
    """Дистанция до ближайшей машины СПЕРЕДИ в той же полосе, бампер к бамперу.
    Если впереди грузовик — добавляется запас TRUCK_EXTRA."""
    best = float('inf')
    for o in vehicles:
        if o is c or o.dir != c.dir:
            continue
        # зазор: половина длины себя + половина длины впередиидущего
        margin = c.length / 2 + o.length / 2
        if getattr(o, 'is_truck', False):
            margin += TRUCK_EXTRA           # перед грузовиком держимся дальше
        if c.dir == 'N' and abs(o.x - c.x) < 12:
            d = o.y - c.y
            if d > 0: best = min(best, d - margin)
        elif c.dir == 'S' and abs(o.x - c.x) < 12:
            d = c.y - o.y
            if d > 0: best = min(best, d - margin)
        elif c.dir == 'W' and abs(o.y - c.y) < 12:
            d = o.x - c.x
            if d > 0: best = min(best, d - margin)
        elif c.dir == 'E' and abs(o.y - c.y) < 12:
            d = c.x - o.x
            if d > 0: best = min(best, d - margin)
    return best


# ---------- Свободна ли моя полоса от меня до стоп-линии? ----------
def lane_clear_to_line(c, vehicles):
    """True, если между машиной c и её стоп-линией нет других машин
    её направления (можно проехать на красный, никому не помешав)."""
    for o in vehicles:
        if o is c or o.dir != c.dir:
            continue
        same_lane = ahead = False
        if c.dir == 'N' and abs(o.x - c.x) < 12:
            same_lane, ahead = True, o.y > c.y
        elif c.dir == 'S' and abs(o.x - c.x) < 12:
            same_lane, ahead = True, o.y < c.y
        elif c.dir == 'W' and abs(o.y - c.y) < 12:
            same_lane, ahead = True, o.x > c.x
        elif c.dir == 'E' and abs(o.y - c.y) < 12:
            same_lane, ahead = True, o.x < c.x
        # машина впереди в моей полосе И ещё НЕ проехала стоп-линию —
        # значит, до линии дорога занята
        if same_lane and ahead and o.dist_to_stop() > 0:
            return False
    return True


# ---------- Пешеход на проезжей части впереди транспорта? ----------
def ped_ahead(c, peds):
    for p in peds:
        if not p.on_crosswalk_zone():
            continue
        if c.dir == 'N' and abs(p.pos[0] - c.x) < 25 and p.pos[1] > c.y:
            return True
        if c.dir == 'S' and abs(p.pos[0] - c.x) < 25 and p.pos[1] < c.y:
            return True
        if c.dir == 'W' and abs(p.pos[1] - c.y) < 25 and p.pos[0] > c.x:
            return True
        if c.dir == 'E' and abs(p.pos[1] - c.y) < 25 and p.pos[0] < c.x:
            return True
    return False


# ---------- Риск столкновения с нарушителем на перекрёстке ----------
def collision_risk(c, violators):
    """True, если честная машина c и нарушитель приедут на точку пересечения
    своих траекторий почти одновременно (ближе VIOL_YIELD_DIST пикселей)."""
    for v in violators:
        # одинаковое направление не считается: там мешает просто машина впереди
        if (c.dir in 'NS' and v.dir in 'NS') or (c.dir in 'WE' and v.dir in 'WE'):
            continue
        if c.dir in 'NS':      # c едет вертикально, v — горизонтально
            t_c = (v.y - c.y) / c.dy       # тики до точки встречи (c.x, v.y)
            t_v = (c.x - v.x) / v.dx
        else:                  # c едет горизонтально, v — вертикально
            t_c = (v.x - c.x) / c.dx       # тики до точки встречи (v.x, c.y)
            t_v = (c.y - v.y) / v.dy
        if t_c > 0 and t_v > 0 and abs(t_c - t_v) * CAR_SPEED < VIOL_YIELD_DIST:
            return True        # приедем "в одно окно" — пропускаем нарушителя
    return False


# ---------- Ночь: главная дорога (W/E) свободна в пределах NIGHT_GAP? ----------
def main_road_clear(vehicles):
    """True, если ни одна машина главной (горизонтальной) дороги не ближе
    NIGHT_GAP пикселей к центру — машине со второстепенной можно выезжать."""
    for o in vehicles:
        if o.dir in 'NS':
            continue
        if abs(o.x - CENTER[0]) < NIGHT_GAP:
            return False
    return True
# ---------- Встречная машина близко к перекрёстку? (для поворота налево) ----------
def oncoming_near(c, vehicles, dist=YIELD_DIST):
    """True, если по встречному направлению едет машина ближе dist пикселей
    к центру — поворачивающей налево надо её пропустить."""
    opp = {'N': 'S', 'S': 'N', 'W': 'E', 'E': 'W'}[c.dir]
    for o in vehicles:
        if o is c or o.dir != opp:
            continue
        if o.dist_to_stop() < -20:           # встречка уже проехала — не мешает
            continue
        if c.dir in 'NS':
            if abs(o.x - CENTER[0]) < ROAD_W and abs(o.y - CENTER[1]) < dist:
                return True
        else:
            if abs(o.y - CENTER[1]) < H_ROAD_W // 2 and abs(o.x - CENTER[0]) < dist:
                return True
    return False