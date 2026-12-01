# fines.py — расчёт ожидаемого количества штрафов по формуле:
#   N_штрафов = Σ_часы Σ_направления ( Q_i · P_наруш,i · k_фиксации )
# Q_i — фактический поток из симулятора (авт./ч).
# P_наруш,i — вероятность нарушения, согласованная с имитационной моделью:
#   в симуляции машина нарушает с вероятностью VIOL_TICK_PROB·viol_mult КАЖДЫЙ
#   тик ожидания на красном, поэтому:
#   P = (доля приехавших на красный) · (вероятность нарушить за среднее ожидание)
#       · (нелинейная поправка загрузки X, при X > 0.85)
# k_фиксации — доля нарушений, фиксируемая камерами.
import math

from config import VIOL_TICK_PROB
from schedule import MODES, FPS

# ---------- Исходные данные ----------
K_FIX = 0.3           # k_фиксации — доля нарушений, фиксируемая камерами
SAT_FLOW = 1800       # насыщенный поток, авт./ч на полосу (для загрузки X)
X1, X2 = 0.70, 0.85   # пороги загрузки: линейный / нелинейный рост поправки
X_GRID = 0.90         # порог загрузки для выезда в затор (п. 13.2 ПДД)
LANES = {'N': 1, 'S': 1, 'W': 2, 'E': 2}


def load_factor(x):
    """Нелинейная поправка загрузки: 1 при X ≤ 0.7, линейно до 0.85,
    экспоненциально после (требование методики)."""
    if x <= X1:
        return 1.0
    if x <= X2:
        return 1 + 3 * (x - X1)
    return min(25.0, 1.45 * math.exp(4 * (x - X2)))


def p_red(x, viol_mult, red_ticks, cycle_ticks):
    """Вероятность проезда на красный за проезд одной машиной.
    Использует ТЕ ЖЕ параметры, что и имитационная модель (VIOL_TICK_PROB,
    viol_mult, длительности фаз), без подгоночных констант."""
    p_arrive_red = red_ticks / cycle_ticks                 # приехали на красный
    p_tick = VIOL_TICK_PROB * viol_mult                    # тиковая вероятность (как в main.py)
    wait = red_ticks / 2                                   # среднее ожидание, тиков
    p_while = 1 - (1 - p_tick) ** wait                     # накопительно, как в симуляции
    return p_arrive_red * p_while * load_factor(x)


def p_grid(x):
    """Вероятность выезда на перекрёсток при заторе (п. 13.2 ПДД):
    ноль до X = 0.9, затем экспоненциальный рост."""
    if x <= X_GRID:
        return 0.0
    return min(0.4, 0.01 * math.exp(8 * (x - X_GRID)))


def _mode_for_hour(hour):
    """Имя режима для часа суток (тот же алгоритм, что у Schedule._mode_for)."""
    current = 'night'
    for start, mode in [(0, 'night'), (6, 'morning_peak'), (10, 'day'),
                        (17, 'evening_peak'), (20, 'evening'), (23, 'night')]:
        if hour >= start:
            current = mode
    return current


def hour_rows(flows, hour):
    """Расчёт за один час. flows = {направление: число машин за час}.
    Возвращает (итого_штрафов_за_час, строки_таблицы, имя_режима)."""
    mode = MODES[_mode_for_hour(hour)]
    g_ns, g_ew, y = mode['green_ns'], mode['green_ew'], mode['yellow']
    cycle_ticks = g_ns + g_ew + 2 * y
    c_sec = cycle_ticks / FPS
    total, rows = 0.0, []
    for d in 'NSWE':
        q = flows.get(d, 0)                            # фактический поток из симуляции
        g_sec = (g_ns if d in 'NS' else g_ew) / FPS    # зелёная фаза направления, сек
        n_max = (g_sec / c_sec) * SAT_FLOW * LANES[d]  # пропускная способность
        x = q / n_max if n_max > 0 else 0.0          # коэффициент загрузки
        # красная фаза направления: все фазы, кроме своей зелёной
        red_ticks = (g_ew if d in 'NS' else g_ns) + 4 * y
        pr = p_red(x, mode['viol_mult'], red_ticks, cycle_ticks)
        pg = p_grid(x)
        f = q * (pr + pg) * K_FIX                      # формула с доски
        total += f
        rows.append((d, q, g_sec, c_sec, n_max, x, pr, pg, f))
    return total, rows, mode['name']


def write_report(flow_by_hour, fines_actual):
    """Дописать суточную таблицу в fines_report.txt.
    flow_by_hour = {час: {направление: число машин}}, fines_actual — нарушения
    из самой симуляции за эти сутки. Возвращает расчётный итог за сутки."""
    grand = 0.0
    with open('fines_report.txt', 'a', encoding='utf-8') as f:
        f.write('=' * 108 + '\n')
        f.write(f'ОТЧЁТ ЗА СУТКИ   N = Σ Q·(P_красн + P_затор)·k_фикс,  k_фикс = {K_FIX}\n')
        f.write('P_красн = (доля приехавших на красный)·(1-(1-VIOL_TICK_PROB·viol_mult)^(red/2))·f(X)\n')
        f.write(f'{"Час":>4} {"Напр":>5} {"Q,авт/ч":>8} {"G,с":>6} {"C,с":>6} '
                f'{"N_max":>7} {"X":>6} {"P_красн":>8} {"P_затор":>8} {"Штрафов":>9}\n')
        for hour in sorted(flow_by_hour):
            total, rows, mode_name = hour_rows(flow_by_hour[hour], hour)
            grand += total
            f.write(f'--- {hour:02d}:00  режим: {mode_name} ---\n')
            for d, q, g, c, nmax, x, pr, pg, fr in rows:
                f.write(f'{hour:>4} {d:>5} {q:>8} {g:>6.1f} {c:>6.1f} {nmax:>7.0f} '
                        f'{x:>6.2f} {pr:>8.3f} {pg:>8.3f} {fr:>9.1f}\n')
            f.write(f'    итого за час: {total:.1f}\n')
        f.write(f'ИТОГО расчёт за сутки: {grand:.1f}\n')
        f.write(f'Факт нарушений в симуляции: {fines_actual}\n')
        ratio = grand / fines_actual if fines_actual else 0.0
        f.write(f'Отношение расчёт/симуляция: {ratio:.2f}\n\n')
    return grand