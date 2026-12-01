# schedule.py — программа работы светофоров по времени суток
#
# Масштаб времени: 1 секунда реальной работы = 1 минута симуляции,
#                  1 минута реального времени = 1 час симуляции.

FPS = 60
TICKS_PER_SIM_MINUTE = FPS        # за сколько тиков проходит 1 сим. минута
                                  # уменьшите, чтобы время шло быстрее

# ---------- Режимы работы (задаются параметрами) ----------
MODES = {
    'night': {
        'name': 'Ночь',
        'green_ns': 180,
        'green_ew': 180,
        'yellow': 50,
        'car_mult': 0.3,
        'ped_mult': 0.3,
        'tram_mult': 0,
        'viol_mult': 2.0,
    },
    'morning_peak': {
        'name': 'Утренний пик',
        'green_ns': 350,      # фаза N/S длиннее — основной поток
        'green_ew': 220,
        'yellow': 60,
        'car_mult': 1.6,
        'ped_mult': 1.4,
        'tram_mult': 1.5,
        'viol_mult': 1.0,
    },
    'day': {
        'name': 'День',
        'green_ns': 300,
        'green_ew': 250,
        'yellow': 60,
        'car_mult': 1.0,
        'ped_mult': 1.0,
        'tram_mult': 1.0,
        'viol_mult': 1.0,
    },
    'evening_peak': {
        'name': 'Вечерний пик',
        'green_ns': 350,
        'green_ew': 220,
        'yellow': 60,
        'car_mult': 1.7,
        'ped_mult': 1.2,
        'tram_mult': 1.5,
        'viol_mult': 1.0,
    },
    'evening': {
        'name': 'Вечер',
        'green_ns': 250,
        'green_ew': 250,
        'yellow': 60,
        'car_mult': 0.8,
        'ped_mult': 0.7,
        'tram_mult': 0.9,
        'viol_mult': 1.0,
    },
}

# ---------- Расписание: (час начала, имя режима) ----------
# Должно начинаться с 0:00 и покрывать сутки.
TIMETABLE = [
    (0,  'night'),          # 00:00–06:00
    (6,  'morning_peak'),   # 06:00–10:00
    (10, 'day'),            # 10:00–17:00
    (17, 'evening_peak'),   # 17:00–20:00
    (20, 'evening'),        # 20:00–23:00
    (23, 'night'),          # 23:00–24:00
]

# ---------- Ночной нерегулируемый режим ----------
NIGHT_GAP = 130        # свободный просвет на главной дороге (пикс. от центра),
                       # нужный машине со второстепенной для выезда
PED_GREEN_TIME = 12    # секунды — длительность пешеходного перехода ночью
PED_GREEN_TICKS = int(PED_GREEN_TIME * FPS)   # то же в тиках (720 при 60 FPS)

class Schedule:
    """Счётчик времени и выбор режима по расписанию."""
    def set_time(self, hour, minute=0):
        """Установить время суток (вызывается из ввода с клавиатуры)."""
        self.minutes = (int(hour) % 24) * 60 + (int(minute) % 60)
        self.mode = self._mode_for(self.minutes)
    def __init__(self, start_hour=6, start_minute=30):
        self.minutes = start_hour * 60 + start_minute  # сим. время, минуты
        self.mode = self._mode_for(self.minutes)

    def _mode_for(self, minutes):
        hour = (int(minutes) // 60) % 24
        current = TIMETABLE[0][1]
        for start_hour, mode in TIMETABLE:
            if hour >= start_hour:
                current = mode
            else:
                break
        return current

    @property
    def params(self):
        """Параметры текущего режима (длительности фаз, множители)."""
        return MODES[self.mode]

    def update(self):
        """Вызывать каждый тик. Возвращает True, если режим сменился."""
        old = self.mode
        self.minutes = (self.minutes + 1 / TICKS_PER_SIM_MINUTE) % (24 * 60)
        self.mode = self._mode_for(self.minutes)
        return self.mode != old

    def clock(self):
        """Текущее сим. время строкой 'ЧЧ:ММ'."""
        h = int(self.minutes) // 60
        m = int(self.minutes) % 60
        return f"{h:02d}:{m:02d}"