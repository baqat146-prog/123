"""
Этап 1: Генерация данных для частной клиники
Тема: Записи пациентов, нагрузка на врачей по специальностям, процент повторных приёмов
"""

import sqlite3
import random
import os
from datetime import datetime, timedelta
from faker import Faker

fake = Faker('ru_RU')
random.seed(42)
Faker.seed(42)

DB_PATH = r'C:\Users\champ\OneDrive\Desktop\1\clinic.db'

# === Справочные данные ===
SPECIALTIES = [
    ('Терапевт',        30),   # базовая ставка за приём (у.е.)
    ('Кардиолог',       60),
    ('Невролог',        55),
    ('Ортопед',         65),
    ('Дерматолог',      45),
    ('Офтальмолог',     50),
    ('Эндокринолог',    60),
    ('Гастроэнтеролог', 55),
]

VISIT_STATUSES   = ['завершён', 'отменён', 'не явился']
VISIT_TYPES      = ['первичный', 'повторный']
COMPLAINT_POOL   = [
    'боль в груди', 'головная боль', 'боль в спине', 'усталость',
    'кашель', 'боль в животе', 'проблемы со зрением', 'сыпь на коже',
    'боль в суставах', 'повышенное давление', 'головокружение',
    'боль в горле', 'онемение конечностей', 'одышка',
]
DIAGNOSIS_POOL   = [
    'ОРЗ', 'Гипертония', 'Остеохондроз', 'Гастрит', 'Мигрень',
    'Конъюнктивит', 'Дерматит', 'Сахарный диабет 2 типа',
    'ИБС', 'Артроз', 'Вегето-сосудистая дистония',
    'Язвенная болезнь', 'Ринит аллергический', 'Синусит',
]

# ============================================================
def create_tables(conn):
    conn.executescript("""
    PRAGMA foreign_keys = ON;

    CREATE TABLE IF NOT EXISTS specialties (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        name        TEXT    NOT NULL UNIQUE,
        base_rate   REAL    NOT NULL
    );

    CREATE TABLE IF NOT EXISTS doctors (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        full_name       TEXT    NOT NULL,
        specialty_id    INTEGER NOT NULL REFERENCES specialties(id),
        experience_yrs  INTEGER NOT NULL,
        rating          REAL    NOT NULL,
        is_active       INTEGER NOT NULL DEFAULT 1
    );

    CREATE TABLE IF NOT EXISTS patients (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        full_name       TEXT    NOT NULL,
        birth_date      TEXT    NOT NULL,
        gender          TEXT    NOT NULL CHECK(gender IN ('М','Ж')),
        phone           TEXT,
        registered_at   TEXT    NOT NULL
    );

    CREATE TABLE IF NOT EXISTS appointments (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id      INTEGER NOT NULL REFERENCES patients(id),
        doctor_id       INTEGER NOT NULL REFERENCES doctors(id),
        scheduled_at    TEXT    NOT NULL,
        duration_min    INTEGER NOT NULL,
        visit_type      TEXT    NOT NULL,
        status          TEXT    NOT NULL,
        complaint       TEXT,
        diagnosis       TEXT,
        cost            REAL
    );
    """)
    conn.commit()
    print("✅ Таблицы созданы")

# ============================================================
def seed_specialties(conn):
    conn.executemany(
        "INSERT OR IGNORE INTO specialties (name, base_rate) VALUES (?, ?)",
        SPECIALTIES
    )
    conn.commit()
    print("✅ Специальности загружены")

# ============================================================
def seed_doctors(conn):
    rows = []
    for spec_id, (spec_name, _) in enumerate(SPECIALTIES, start=1):
        n_doctors = random.randint(3, 6)
        for _ in range(n_doctors):
            rows.append((
                fake.last_name() + ' ' + fake.first_name() + ' ' + fake.middle_name(),
                spec_id,
                random.randint(2, 30),
                round(random.uniform(3.5, 5.0), 1),
                1,
            ))
    conn.executemany(
        "INSERT INTO doctors (full_name, specialty_id, experience_yrs, rating, is_active) "
        "VALUES (?, ?, ?, ?, ?)",
        rows
    )
    conn.commit()
    doc_count = conn.execute("SELECT COUNT(*) FROM doctors").fetchone()[0]
    print(f"✅ Врачей загружено: {doc_count}")

# ============================================================
def seed_patients(conn, n=250):
    rows = []
    start = datetime(1950, 1, 1)
    end   = datetime(2005, 12, 31)
    delta = (end - start).days
    for _ in range(n):
        bd = start + timedelta(days=random.randint(0, delta))
        reg = datetime(2022, 1, 1) + timedelta(days=random.randint(0, 365*2+180))
        rows.append((
            fake.last_name() + ' ' + fake.first_name() + ' ' + fake.middle_name(),
            bd.strftime('%Y-%m-%d'),
            random.choice(['М', 'Ж']),
            fake.phone_number()[:20],
            reg.strftime('%Y-%m-%d'),
        ))
    conn.executemany(
        "INSERT INTO patients (full_name, birth_date, gender, phone, registered_at) "
        "VALUES (?, ?, ?, ?, ?)",
        rows
    )
    conn.commit()
    print(f"✅ Пациентов загружено: {n}")

# ============================================================
def seed_appointments(conn, target=1000):
    doc_ids = [r[0] for r in conn.execute("SELECT id FROM doctors").fetchall()]
    pat_ids = [r[0] for r in conn.execute("SELECT id FROM patients").fetchall()]

    # Отслеживаем первичные визиты пациент→врач
    seen = set()
    rows = []
    start = datetime(2022, 6, 1)
    end   = datetime(2024, 12, 31)
    delta = (end - start).days

    # Получаем базовые ставки докторов
    rate_map = {
        r[0]: r[1]
        for r in conn.execute("""
            SELECT d.id, s.base_rate
            FROM doctors d JOIN specialties s ON d.specialty_id = s.id
        """).fetchall()
    }

    attempts = 0
    while len(rows) < target and attempts < target * 10:
        attempts += 1
        pat_id = random.choice(pat_ids)
        doc_id = random.choice(doc_ids)

        key = (pat_id, doc_id)
        if key in seen:
            visit_type = 'повторный'
        else:
            visit_type = 'первичный'
            seen.add(key)

        dt = start + timedelta(
            days=random.randint(0, delta),
            hours=random.randint(8, 18),
            minutes=random.choice([0, 15, 30, 45])
        )
        status   = random.choices(VISIT_STATUSES, weights=[75, 15, 10])[0]
        duration = random.choice([20, 30, 45, 60])
        base     = rate_map[doc_id]
        cost     = round(base * random.uniform(0.9, 1.5) * (duration / 30), 2) \
                   if status == 'завершён' else None

        rows.append((
            pat_id, doc_id,
            dt.strftime('%Y-%m-%d %H:%M'),
            duration,
            visit_type,
            status,
            random.choice(COMPLAINT_POOL) if status != 'отменён' else None,
            random.choice(DIAGNOSIS_POOL) if status == 'завершён' else None,
            cost,
        ))

    conn.executemany(
        """INSERT INTO appointments
           (patient_id, doctor_id, scheduled_at, duration_min,
            visit_type, status, complaint, diagnosis, cost)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        rows
    )
    conn.commit()
    total = conn.execute("SELECT COUNT(*) FROM appointments").fetchone()[0]
    print(f"✅ Записей загружено: {total}")

# ============================================================
if __name__ == '__main__':
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    conn = sqlite3.connect(DB_PATH)
    create_tables(conn)
    seed_specialties(conn)
    seed_doctors(conn)
    seed_patients(conn, n=250)
    seed_appointments(conn, target=1000)
    conn.close()
    print("\n🎉 База данных clinic.db успешно создана!")