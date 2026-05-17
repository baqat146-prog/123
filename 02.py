"""
Этап 1 — Часть 2: 30 SQL-запросов к базе данных частной клиники
Тема: нагрузка на врачей по специальностям, процент повторных приёмов
"""

import sqlite3

DB_PATH = r'C:\Users\champ\OneDrive\Desktop\1\clinic.db'
conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row

def run(title, sql, params=()):
    print(f"\n{'='*65}")
    print(f"  {title}")
    print('='*65)
    rows = conn.execute(sql, params).fetchall()
    if rows:
        cols = rows[0].keys()
        col_w = {c: max(len(c), max(len(str(r[c])) for r in rows)) for c in cols}
        header = "  ".join(c.ljust(col_w[c]) for c in cols)
        print(header)
        print("-" * len(header))
        for r in rows[:10]:          # показываем до 10 строк
            print("  ".join(str(r[c]).ljust(col_w[c]) for c in cols))
        if len(rows) > 10:
            print(f"  ... ещё {len(rows)-10} строк")
    else:
        print("  (нет данных)")

# ─────────────────────────────────────────────
# БЛОК 1: Простые SELECT с WHERE (5 запросов)
# ─────────────────────────────────────────────

run("1. Все завершённые приёмы дороже 100 у.е.",
"""
SELECT a.id, p.full_name AS patient, d.full_name AS doctor,
       a.scheduled_at, a.cost
FROM   appointments a
JOIN   patients p ON p.id = a.patient_id
JOIN   doctors  d ON d.id = a.doctor_id
WHERE  a.status = 'завершён' AND a.cost > 100
ORDER  BY a.cost DESC
LIMIT  15
""")

run("2. Пациенты мужского пола, родившиеся до 1970 г.",
"""
SELECT id, full_name, birth_date, gender
FROM   patients
WHERE  gender = 'М' AND birth_date < '1970-01-01'
ORDER  BY birth_date
""")

run("3. Врачи-кардиологи с опытом ≥ 10 лет и рейтингом ≥ 4.5",
"""
SELECT d.full_name, d.experience_yrs, d.rating
FROM   doctors d
JOIN   specialties s ON s.id = d.specialty_id
WHERE  s.name = 'Кардиолог'
  AND  d.experience_yrs >= 10
  AND  d.rating >= 4.5
ORDER  BY d.rating DESC
""")

run("4. Записи, отменённые в 2023 году",
"""
SELECT a.id, p.full_name AS patient, a.scheduled_at, a.status
FROM   appointments a
JOIN   patients p ON p.id = a.patient_id
WHERE  a.status = 'отменён'
  AND  a.scheduled_at BETWEEN '2023-01-01' AND '2023-12-31 23:59'
ORDER  BY a.scheduled_at
""")

run("5. Повторные приёмы с длительностью 60 мин",
"""
SELECT a.id, p.full_name AS patient, d.full_name AS doctor,
       a.scheduled_at, a.duration_min, a.visit_type
FROM   appointments a
JOIN   patients p ON p.id = a.patient_id
JOIN   doctors  d ON d.id = a.doctor_id
WHERE  a.visit_type = 'повторный' AND a.duration_min = 60
ORDER  BY a.scheduled_at DESC
LIMIT  10
""")

# ─────────────────────────────────────────────
# БЛОК 2: Агрегации GROUP BY + HAVING (5)
# ─────────────────────────────────────────────

run("6. Количество приёмов по специальностям (только завершённые)",
"""
SELECT s.name AS specialty,
       COUNT(*)              AS total_visits,
       ROUND(AVG(a.cost), 2) AS avg_cost,
       ROUND(SUM(a.cost), 2) AS total_revenue
FROM   appointments a
JOIN   doctors d ON d.id = a.doctor_id
JOIN   specialties s ON s.id = d.specialty_id
WHERE  a.status = 'завершён'
GROUP  BY s.name
ORDER  BY total_visits DESC
""")

run("7. Врачи с > 40 приёмами за 2023 год",
"""
SELECT d.full_name, s.name AS specialty, COUNT(*) AS visits_2023
FROM   appointments a
JOIN   doctors d ON d.id = a.doctor_id
JOIN   specialties s ON s.id = d.specialty_id
WHERE  a.scheduled_at BETWEEN '2023-01-01' AND '2023-12-31 23:59'
GROUP  BY d.id
HAVING visits_2023 > 40
ORDER  BY visits_2023 DESC
""")

run("8. Среднее время приёма по статусу записи",
"""
SELECT status,
       COUNT(*)                     AS cnt,
       ROUND(AVG(duration_min), 1)  AS avg_duration_min,
       ROUND(SUM(duration_min)/60.0,1) AS total_hours
FROM   appointments
GROUP  BY status
""")

run("9. Пациенты с ≥ 5 посещениями (самые лояльные)",
"""
SELECT p.full_name, p.gender,
       COUNT(*) AS total_appointments,
       COUNT(CASE WHEN a.visit_type='повторный' THEN 1 END) AS repeat_cnt
FROM   appointments a
JOIN   patients p ON p.id = a.patient_id
WHERE  a.status = 'завершён'
GROUP  BY p.id
HAVING total_appointments >= 5
ORDER  BY total_appointments DESC
""")

run("10. Топ-5 диагнозов по частоте постановки",
"""
SELECT diagnosis, COUNT(*) AS freq
FROM   appointments
WHERE  diagnosis IS NOT NULL
GROUP  BY diagnosis
HAVING freq > 5
ORDER  BY freq DESC
LIMIT  5
""")

# ─────────────────────────────────────────────
# БЛОК 3: JOIN (10 запросов)
# ─────────────────────────────────────────────

run("11. Полная информация о последних 10 завершённых приёмах",
"""
SELECT a.id,
       p.full_name  AS patient,
       d.full_name  AS doctor,
       s.name       AS specialty,
       a.scheduled_at, a.visit_type, a.diagnosis, a.cost
FROM   appointments a
JOIN   patients    p ON p.id = a.patient_id
JOIN   doctors     d ON d.id = a.doctor_id
JOIN   specialties s ON s.id = d.specialty_id
WHERE  a.status = 'завершён'
ORDER  BY a.scheduled_at DESC
LIMIT  10
""")

run("12. Нагрузка на каждого врача: приёмов / рабочих часов",
"""
SELECT d.full_name, s.name AS specialty,
       COUNT(*)                          AS total_appts,
       ROUND(SUM(a.duration_min)/60.0,1) AS total_hours,
       ROUND(AVG(a.duration_min),1)      AS avg_min_per_appt
FROM   appointments a
JOIN   doctors     d ON d.id = a.doctor_id
JOIN   specialties s ON s.id = d.specialty_id
GROUP  BY d.id
ORDER  BY total_appts DESC
LIMIT  10
""")

run("13. Процент повторных приёмов по каждому врачу",
"""
SELECT d.full_name, s.name AS specialty,
       COUNT(*) AS total,
       SUM(CASE WHEN a.visit_type='повторный' THEN 1 ELSE 0 END) AS repeat_cnt,
       ROUND(100.0 * SUM(CASE WHEN a.visit_type='повторный' THEN 1 ELSE 0 END) / COUNT(*), 1)
           AS repeat_pct
FROM   appointments a
JOIN   doctors     d ON d.id = a.doctor_id
JOIN   specialties s ON s.id = d.specialty_id
WHERE  a.status = 'завершён'
GROUP  BY d.id
HAVING total >= 10
ORDER  BY repeat_pct DESC
LIMIT  10
""")

run("14. Выручка клиники по месяцам и специальностям (2023)",
"""
SELECT strftime('%Y-%m', a.scheduled_at) AS month,
       s.name                            AS specialty,
       COUNT(*)                          AS visits,
       ROUND(SUM(a.cost), 2)             AS revenue
FROM   appointments a
JOIN   doctors     d ON d.id = a.doctor_id
JOIN   specialties s ON s.id = d.specialty_id
WHERE  a.status = 'завершён'
  AND  a.scheduled_at BETWEEN '2023-01-01' AND '2023-12-31 23:59'
GROUP  BY month, s.name
ORDER  BY month, revenue DESC
""")

run("15. Пациенты, которые посещали ≥ 3 разных специальности",
"""
SELECT p.full_name,
       COUNT(DISTINCT d.specialty_id) AS distinct_specs,
       COUNT(*)                       AS total_visits
FROM   appointments a
JOIN   patients p ON p.id = a.patient_id
JOIN   doctors  d ON d.id = a.doctor_id
WHERE  a.status = 'завершён'
GROUP  BY p.id
HAVING distinct_specs >= 3
ORDER  BY distinct_specs DESC
""")

run("16. Средний рейтинг врачей по специальности vs средняя нагрузка",
"""
SELECT s.name AS specialty,
       COUNT(DISTINCT d.id)       AS num_doctors,
       ROUND(AVG(d.rating), 2)    AS avg_rating,
       COUNT(a.id)                AS total_appts,
       ROUND(1.0*COUNT(a.id) / COUNT(DISTINCT d.id), 1) AS appts_per_doctor
FROM   doctors d
JOIN   specialties s ON s.id = d.specialty_id
LEFT   JOIN appointments a ON a.doctor_id = d.id AND a.status = 'завершён'
GROUP  BY s.name
ORDER  BY appts_per_doctor DESC
""")

run("17. Пациенты, записавшиеся к одному врачу более 3 раз",
"""
SELECT p.full_name AS patient,
       d.full_name AS doctor,
       s.name      AS specialty,
       COUNT(*)    AS visit_count
FROM   appointments a
JOIN   patients    p ON p.id = a.patient_id
JOIN   doctors     d ON d.id = a.doctor_id
JOIN   specialties s ON s.id = d.specialty_id
WHERE  a.status = 'завершён'
GROUP  BY a.patient_id, a.doctor_id
HAVING visit_count > 3
ORDER  BY visit_count DESC
""")

run("18. Дни недели с наибольшим количеством записей",
"""
SELECT CASE CAST(strftime('%w', scheduled_at) AS INTEGER)
           WHEN 0 THEN 'Воскресенье'
           WHEN 1 THEN 'Понедельник'
           WHEN 2 THEN 'Вторник'
           WHEN 3 THEN 'Среда'
           WHEN 4 THEN 'Четверг'
           WHEN 5 THEN 'Пятница'
           ELSE        'Суббота'
       END AS weekday,
       COUNT(*) AS total_appts,
       ROUND(100.0*COUNT(*) / (SELECT COUNT(*) FROM appointments), 1) AS pct
FROM   appointments
GROUP  BY strftime('%w', scheduled_at)
ORDER  BY total_appts DESC
""")

run("19. Топ-3 врача по выручке за каждый год",
"""
SELECT yr, full_name, specialty, revenue FROM (
    SELECT strftime('%Y', a.scheduled_at) AS yr,
           d.full_name,
           s.name AS specialty,
           ROUND(SUM(a.cost), 2) AS revenue,
           RANK() OVER (PARTITION BY strftime('%Y', a.scheduled_at)
                        ORDER BY SUM(a.cost) DESC) AS rnk
    FROM   appointments a
    JOIN   doctors     d ON d.id = a.doctor_id
    JOIN   specialties s ON s.id = d.specialty_id
    WHERE  a.status = 'завершён'
    GROUP  BY yr, d.id
)
WHERE rnk <= 3
ORDER BY yr, rnk
""")

run("20. Конверсия первичных приёмов в повторные по специальности",
"""
SELECT s.name AS specialty,
       SUM(CASE WHEN a.visit_type='первичный'  THEN 1 ELSE 0 END) AS primary_cnt,
       SUM(CASE WHEN a.visit_type='повторный'  THEN 1 ELSE 0 END) AS repeat_cnt,
       ROUND(100.0 *
             SUM(CASE WHEN a.visit_type='повторный' THEN 1 ELSE 0 END) /
             NULLIF(SUM(CASE WHEN a.visit_type='первичный' THEN 1 ELSE 0 END), 0),
       1) AS conversion_pct
FROM   appointments a
JOIN   doctors     d ON d.id = a.doctor_id
JOIN   specialties s ON s.id = d.specialty_id
WHERE  a.status = 'завершён'
GROUP  BY s.name
ORDER  BY conversion_pct DESC
""")

# ─────────────────────────────────────────────
# БЛОК 4: Оконные функции OVER (5)
# ─────────────────────────────────────────────

run("21. Ранг врачей по количеству приёмов внутри специальности",
"""
SELECT d.full_name, s.name AS specialty,
       COUNT(*)   AS appts,
       RANK() OVER (PARTITION BY s.name ORDER BY COUNT(*) DESC) AS rank_in_spec
FROM   appointments a
JOIN   doctors     d ON d.id = a.doctor_id
JOIN   specialties s ON s.id = d.specialty_id
WHERE  a.status = 'завершён'
GROUP  BY d.id
ORDER  BY s.name, rank_in_spec
""")

run("22. Накопительная выручка по месяцам (нарастающий итог 2023)",
"""
WITH monthly AS (
    SELECT strftime('%Y-%m', scheduled_at) AS month,
           ROUND(SUM(cost), 2) AS revenue
    FROM   appointments
    WHERE  status = 'завершён'
      AND  scheduled_at BETWEEN '2023-01-01' AND '2023-12-31 23:59'
    GROUP  BY month
)
SELECT month, revenue,
       ROUND(SUM(revenue) OVER (ORDER BY month ROWS UNBOUNDED PRECEDING), 2)
           AS cumulative_revenue
FROM   monthly
ORDER  BY month
""")

run("23. Скользящее среднее приёмов за 3 месяца (2023)",
"""
WITH monthly_cnt AS (
    SELECT strftime('%Y-%m', scheduled_at) AS month,
           COUNT(*) AS cnt
    FROM   appointments
    WHERE  scheduled_at BETWEEN '2023-01-01' AND '2023-12-31 23:59'
    GROUP  BY month
)
SELECT month, cnt,
       ROUND(AVG(cnt) OVER (ORDER BY month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 1)
           AS rolling_avg_3m
FROM   monthly_cnt
ORDER  BY month
""")

run("24. % вклада каждого врача в общую выручку специальности",
"""
WITH doc_rev AS (
    SELECT d.id AS doc_id, d.full_name, s.name AS specialty,
           ROUND(SUM(a.cost), 2) AS doc_revenue
    FROM   appointments a
    JOIN   doctors     d ON d.id = a.doctor_id
    JOIN   specialties s ON s.id = d.specialty_id
    WHERE  a.status = 'завершён'
    GROUP  BY d.id
)
SELECT full_name, specialty, doc_revenue,
       ROUND(100.0 * doc_revenue /
             SUM(doc_revenue) OVER (PARTITION BY specialty), 1) AS pct_of_specialty
FROM   doc_rev
ORDER  BY specialty, pct_of_specialty DESC
""")

run("25. Порядковый номер визита каждого пациента к одному врачу",
"""
SELECT p.full_name AS patient,
       d.full_name AS doctor,
       a.scheduled_at,
       ROW_NUMBER() OVER (PARTITION BY a.patient_id, a.doctor_id
                          ORDER BY a.scheduled_at) AS visit_number
FROM   appointments a
JOIN   patients p ON p.id = a.patient_id
JOIN   doctors  d ON d.id = a.doctor_id
WHERE  a.status = 'завершён'
ORDER  BY patient, doctor, visit_number
LIMIT  20
""")

# ─────────────────────────────────────────────
# БЛОК 5: Подзапросы и CTE (5)
# ─────────────────────────────────────────────

run("26. Врачи с нагрузкой выше средней по своей специальности (CTE)",
"""
WITH spec_avg AS (
    SELECT d.specialty_id,
           AVG(cnt) AS avg_cnt
    FROM (
        SELECT doctor_id, COUNT(*) AS cnt
        FROM   appointments
        WHERE  status = 'завершён'
        GROUP  BY doctor_id
    ) t
    JOIN doctors d ON d.id = t.doctor_id
    GROUP BY d.specialty_id
),
doc_cnt AS (
    SELECT doctor_id, COUNT(*) AS cnt
    FROM   appointments
    WHERE  status = 'завершён'
    GROUP  BY doctor_id
)
SELECT d.full_name, s.name AS specialty,
       dc.cnt AS appointments,
       ROUND(sa.avg_cnt, 1) AS spec_avg
FROM   doc_cnt dc
JOIN   doctors     d  ON d.id  = dc.doctor_id
JOIN   specialties s  ON s.id  = d.specialty_id
JOIN   spec_avg    sa ON sa.specialty_id = d.specialty_id
WHERE  dc.cnt > sa.avg_cnt
ORDER  BY specialty, appointments DESC
""")

run("27. Пациенты, у которых все визиты завершены (нет отмен/неявок) — подзапрос",
"""
SELECT p.full_name, COUNT(*) AS total_visits
FROM   patients p
JOIN   appointments a ON a.patient_id = p.id
WHERE  p.id NOT IN (
    SELECT DISTINCT patient_id
    FROM   appointments
    WHERE  status IN ('отменён', 'не явился')
)
GROUP  BY p.id
HAVING total_visits >= 3
ORDER  BY total_visits DESC
""")

run("28. Месяц с максимальной долей повторных приёмов (CTE + подзапрос)",
"""
WITH monthly AS (
    SELECT strftime('%Y-%m', scheduled_at) AS month,
           COUNT(*) AS total,
           SUM(CASE WHEN visit_type='повторный' THEN 1 ELSE 0 END) AS repeats
    FROM   appointments
    WHERE  status = 'завершён'
    GROUP  BY month
)
SELECT month, total, repeats,
       ROUND(100.0 * repeats / total, 1) AS repeat_pct
FROM   monthly
WHERE  repeat_pct = (SELECT MAX(100.0*repeats/total) FROM monthly)
""")

run("29. Среднее время между первым и последним визитом пациента (в днях) по специальности",
"""
WITH pat_span AS (
    SELECT a.patient_id,
           d.specialty_id,
           MIN(a.scheduled_at) AS first_visit,
           MAX(a.scheduled_at) AS last_visit,
           COUNT(*)            AS n_visits
    FROM   appointments a
    JOIN   doctors d ON d.id = a.doctor_id
    WHERE  a.status = 'завершён'
    GROUP  BY a.patient_id, d.specialty_id
    HAVING n_visits >= 2
)
SELECT s.name AS specialty,
       ROUND(AVG( CAST(julianday(last_visit) - julianday(first_visit) AS REAL) ), 1)
           AS avg_span_days,
       COUNT(*) AS patient_specialty_pairs
FROM   pat_span ps
JOIN   specialties s ON s.id = ps.specialty_id
GROUP  BY s.name
ORDER  BY avg_span_days DESC
""")

run("30. Сводка по KPI клиники: итоговый дашборд одним запросом",
"""
WITH base AS (
    SELECT a.*,
           d.specialty_id,
           s.name AS specialty_name
    FROM   appointments a
    JOIN   doctors     d ON d.id = a.doctor_id
    JOIN   specialties s ON s.id = d.specialty_id
)
SELECT
    COUNT(*)                                                     AS total_records,
    SUM(CASE WHEN status='завершён'  THEN 1 ELSE 0 END)         AS completed,
    SUM(CASE WHEN status='отменён'   THEN 1 ELSE 0 END)         AS cancelled,
    SUM(CASE WHEN status='не явился' THEN 1 ELSE 0 END)         AS no_show,
    ROUND(100.0*SUM(CASE WHEN status='завершён'  THEN 1 ELSE 0 END)/COUNT(*),1) AS completion_pct,
    SUM(CASE WHEN visit_type='повторный' AND status='завершён' THEN 1 ELSE 0 END) AS repeat_visits,
    ROUND(100.0*SUM(CASE WHEN visit_type='повторный' AND status='завершён' THEN 1 ELSE 0 END)
               /NULLIF(SUM(CASE WHEN status='завершён' THEN 1 ELSE 0 END),0),1) AS repeat_pct,
    ROUND(SUM(CASE WHEN status='завершён' THEN cost ELSE 0 END),2) AS total_revenue,
    ROUND(AVG(CASE WHEN status='завершён' THEN cost END),2)      AS avg_check
FROM   base
""")

conn.close()
print("\n\n✅ Все 30 запросов выполнены!")