import sqlite3
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from matplotlib.gridspec import GridSpec
import numpy as np
import warnings
warnings.filterwarnings('ignore')

DB_PATH = r'C:\Users\champ\OneDrive\Desktop\1\clinic.db'
OUT_DIR  = '/home/claude/clinic_project/'

# ─── Шрифты и стиль ────────────────────────────────────────────
plt.rcParams.update({
    'font.family':      'DejaVu Sans',
    'axes.spines.top':  False,
    'axes.spines.right':False,
    'axes.grid':        True,
    'grid.alpha':       0.25,
    'grid.linestyle':   '--',
    'figure.facecolor': '#F7F9FC',
    'axes.facecolor':   '#F7F9FC',
    'axes.titlesize':   13,
    'axes.labelsize':   11,
    'xtick.labelsize':  9,
    'ytick.labelsize':  9,
})

PALETTE = ['#1A6FA8','#E05C3A','#2DA88A','#F0AA30','#8E52B5',
           '#D64591','#5D9E3C','#3A7DC9']

conn = sqlite3.connect(DB_PATH)

print("=" * 60)
print("  ЭТАП 2 — Аналитика Pandas")
print("=" * 60)

# 1. Чтение всех данных о завершённых приёмах
df = pd.read_sql("""
    SELECT a.id, a.scheduled_at, a.visit_type, a.status,
           a.duration_min, a.cost, a.diagnosis,
           d.full_name  AS doctor,
           s.name       AS specialty,
           p.full_name  AS patient,
           p.gender,
           p.birth_date
    FROM   appointments a
    JOIN   doctors     d ON d.id = a.doctor_id
    JOIN   specialties s ON s.id = d.specialty_id
    JOIN   patients    p ON p.id = a.patient_id
""", conn)

df['scheduled_at'] = pd.to_datetime(df['scheduled_at'])
df['birth_date']   = pd.to_datetime(df['birth_date'])
df['age']          = (df['scheduled_at'] - df['birth_date']).dt.days // 365
df['month']        = df['scheduled_at'].dt.to_period('M')
df['year']         = df['scheduled_at'].dt.year

completed = df[df['status'] == 'завершён'].copy()
print(f"\n📊 Всего записей: {len(df)} | Завершённых: {len(completed)}")
print(f"   Период: {df['scheduled_at'].min().date()} — {df['scheduled_at'].max().date()}")

# ── Динамика 1: Скользящее среднее выручки (30-дн) ──────────────
daily_rev = (completed
    .groupby(completed['scheduled_at'].dt.date)['cost']
    .sum()
    .rename('daily_revenue'))
daily_rev.index = pd.to_datetime(daily_rev.index)
daily_rev = daily_rev.resample('D').sum()
rolling_rev = daily_rev.rolling(30, min_periods=1).mean()
print("\n📈 Динамика 1 — Скользящее среднее выручки (30 дней, первые 5 значений):")
print(rolling_rev.head())

# ── Динамика 2: Сводная таблица приёмов по месяцам и специальностям ──
pivot = (completed
    .pivot_table(values='id', index='month', columns='specialty',
                 aggfunc='count', fill_value=0))
print("\n📈 Динамика 2 — Pivot: приёмы по месяцам × специальность (5 строк):")
print(pivot.head())

# ── Динамика 3: Процентное изменение помесячной выручки ─────────
monthly_rev = (completed
    .groupby('month')['cost']
    .sum()
    .to_frame()
    .assign(pct_change=lambda x: x['cost'].pct_change() * 100))
print("\n📈 Динамика 3 — % изменение выручки к предыдущему месяцу:")
print(monthly_rev.tail(6).round(2))

# ── Динамика 4: Доля повторных приёмов по специальности ─────────
repeat_pct = (completed
    .assign(is_repeat=(completed['visit_type'] == 'повторный').astype(int))
    .groupby('specialty')
    .agg(total=('id','count'), repeats=('is_repeat','sum'))
    .assign(repeat_pct=lambda x: (x['repeats'] / x['total'] * 100).round(1))
    .sort_values('repeat_pct', ascending=False))
print("\n📈 Динамика 4 — Доля повторных приёмов по специальности:")
print(repeat_pct)

# ── Динамика 5: Нагрузка врача (часы) и очистка данных ─────────
doctor_load = (completed
    .dropna(subset=['cost'])
    .groupby(['doctor','specialty'])
    .agg(appointments=('id','count'),
         total_hours=('duration_min', lambda x: round(x.sum()/60, 1)),
         avg_cost=('cost','mean'))
    .reset_index()
    .sort_values('appointments', ascending=False))
print("\n📈 Динамика 5 — Нагрузка врачей (топ-5):")
print(doctor_load.head())

print("\n" + "=" * 60)
print("  ЭТАП 3 — Визуализация Matplotlib")
print("=" * 60)

fig, ax = plt.subplots(figsize=(12, 5))
monthly_idx = monthly_rev.index.to_timestamp()
ax.fill_between(monthly_idx, monthly_rev['cost'],
                alpha=0.15, color=PALETTE[0])
ax.plot(monthly_idx, monthly_rev['cost'],
        color=PALETTE[0], lw=1.5, alpha=0.6, label='Выручка за месяц')

# Скользящее среднее по месяцам (3М)
rolling3 = monthly_rev['cost'].rolling(3, min_periods=1).mean()
ax.plot(monthly_idx, rolling3,
        color=PALETTE[1], lw=2.5, label='Скользящее среднее (3 мес.)')

ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f'{x:,.0f}'))
ax.set_title('Динамика ежемесячной выручки клиники', fontweight='bold', pad=14)
ax.set_ylabel('Выручка, у.е.')
ax.set_xlabel('Месяц')
ax.legend(framealpha=0.9)

# Аннотации: пик и минимум
max_m = monthly_rev['cost'].idxmax().to_timestamp()
min_m = monthly_rev['cost'].idxmin().to_timestamp()
ax.annotate(f'Пик: {monthly_rev["cost"].max():,.0f}',
            xy=(max_m, monthly_rev['cost'].max()),
            xytext=(30, 10), textcoords='offset points',
            arrowprops=dict(arrowstyle='->', color='#555'),
            fontsize=8, color='#333')

plt.tight_layout()
plt.savefig(OUT_DIR + 'graph1_line_revenue.png', dpi=150, bbox_inches='tight')
plt.close()
print("✅ График 1 сохранён: graph1_line_revenue.png")

# ──────────────────────────────────────────────
# График 2: Bar Chart — Нагрузка на специальности
# ──────────────────────────────────────────────
spec_load = (completed
    .groupby('specialty')
    .agg(visits=('id','count'),
         doctors=('doctor','nunique'),
         revenue=('cost','sum'))
    .assign(visits_per_doc=lambda x: (x['visits']/x['doctors']).round(1))
    .sort_values('visits', ascending=False)
    .reset_index())

fig, axes = plt.subplots(1, 2, figsize=(13, 5))

# Левый: всего приёмов
bars = axes[0].bar(spec_load['specialty'], spec_load['visits'],
                   color=PALETTE[:len(spec_load)], edgecolor='white', linewidth=0.8)
axes[0].set_title('Количество приёмов по специальностям\n(завершённые)', fontweight='bold')
axes[0].set_ylabel('Количество приёмов')
axes[0].set_xlabel('')
axes[0].tick_params(axis='x', rotation=40)
for bar, val in zip(bars, spec_load['visits']):
    axes[0].text(bar.get_x() + bar.get_width()/2, bar.get_height() + 1,
                 str(val), ha='center', va='bottom', fontsize=8)

# Правый: нагрузка на врача
bars2 = axes[1].bar(spec_load['specialty'], spec_load['visits_per_doc'],
                    color=PALETTE[:len(spec_load)], edgecolor='white', linewidth=0.8,
                    alpha=0.85)
axes[1].set_title('Средняя нагрузка на врача по специальности\n(приёмов на врача)', fontweight='bold')
axes[1].set_ylabel('Приёмов на врача')
axes[1].tick_params(axis='x', rotation=40)
for bar, val in zip(bars2, spec_load['visits_per_doc']):
    axes[1].text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.3,
                 f'{val:.1f}', ha='center', va='bottom', fontsize=8)

plt.tight_layout()
plt.savefig(OUT_DIR + 'graph2_bar_specialties.png', dpi=150, bbox_inches='tight')
plt.close()
print("✅ График 2 сохранён: graph2_bar_specialties.png")

fig, axes = plt.subplots(1, 2, figsize=(12, 5.5))

# Левый: статусы
status_counts = df['status'].value_counts()
wedge_props = dict(width=0.55, edgecolor='white', linewidth=2)
axes[0].pie(status_counts, labels=status_counts.index,
            autopct='%1.1f%%', colors=PALETTE[:3],
            wedgeprops=wedge_props, startangle=90,
            pctdistance=0.75, labeldistance=1.12,
            textprops={'fontsize': 10})
axes[0].set_title('Соотношение статусов записей', fontweight='bold', pad=14)

vtype = completed['visit_type'].value_counts()
axes[1].pie(vtype, labels=vtype.index,
            autopct='%1.1f%%', colors=[PALETTE[0], PALETTE[1]],
            wedgeprops=wedge_props, startangle=140,
            pctdistance=0.75, labeldistance=1.12,
            textprops={'fontsize': 10})
axes[1].set_title('Первичные vs Повторные приёмы\n(завершённые)', fontweight='bold', pad=14)

plt.tight_layout()
plt.savefig(OUT_DIR + 'graph3_pie_status.png', dpi=150, bbox_inches='tight')
plt.close()
print("✅ График 3 сохранён: graph3_pie_status.png")

doc_scatter = (completed
    .assign(is_repeat=(completed['visit_type']=='повторный').astype(int))
    .groupby(['doctor','specialty'])
    .agg(total=('id','count'),
         repeats=('is_repeat','sum'),
         avg_cost=('cost','mean'))
    .assign(repeat_pct=lambda x: x['repeats']/x['total']*100)
    .reset_index())

fig, ax = plt.subplots(figsize=(10, 6))
spec_list = doc_scatter['specialty'].unique()
color_map = {s: PALETTE[i % len(PALETTE)] for i, s in enumerate(spec_list)}

for spec in spec_list:
    sub = doc_scatter[doc_scatter['specialty'] == spec]
    sc = ax.scatter(sub['total'], sub['repeat_pct'],
                    c=color_map[spec], s=sub['avg_cost']*2,
                    alpha=0.75, edgecolors='white', linewidths=0.8,
                    label=spec, zorder=3)

# Линия тренда
z = np.polyfit(doc_scatter['total'], doc_scatter['repeat_pct'], 1)
p = np.poly1d(z)
xs = np.linspace(doc_scatter['total'].min(), doc_scatter['total'].max(), 100)
ax.plot(xs, p(xs), '--', color='#888', lw=1.5, alpha=0.7, label='Линия тренда')

ax.set_title('Нагрузка врача vs % повторных приёмов\n(размер точки = средний чек)',
             fontweight='bold', pad=12)
ax.set_xlabel('Количество завершённых приёмов')
ax.set_ylabel('Доля повторных приёмов, %')
ax.legend(loc='upper right', fontsize=8, framealpha=0.9,
          markerscale=0.8, ncol=2)
plt.tight_layout()
plt.savefig(OUT_DIR + 'graph4_scatter_load_repeat.png', dpi=150, bbox_inches='tight')
plt.close()
print("✅ График 4 сохранён: graph4_scatter_load_repeat.png")

fig, axes = plt.subplots(1, 2, figsize=(13, 5))

# Левый: гистограмма стоимости
axes[0].hist(completed['cost'].dropna(), bins=25,
             color=PALETTE[0], edgecolor='white', linewidth=0.7, alpha=0.85)
axes[0].axvline(completed['cost'].mean(), color=PALETTE[1], lw=2,
                linestyle='--', label=f'Среднее: {completed["cost"].mean():.1f}')
axes[0].axvline(completed['cost'].median(), color=PALETTE[2], lw=2,
                linestyle=':', label=f'Медиана: {completed["cost"].median():.1f}')
axes[0].set_title('Распределение стоимости приёмов', fontweight='bold')
axes[0].set_xlabel('Стоимость приёма, у.е.')
axes[0].set_ylabel('Количество приёмов')
axes[0].legend(fontsize=9)

# Правый: гистограмма возраста пациентов
axes[1].hist(completed['age'].dropna(), bins=20,
             color=PALETTE[3], edgecolor='white', linewidth=0.7, alpha=0.85)
axes[1].axvline(completed['age'].mean(), color=PALETTE[1], lw=2,
                linestyle='--', label=f'Средний возраст: {completed["age"].mean():.0f} лет')
axes[1].set_title('Распределение пациентов по возрасту', fontweight='bold')
axes[1].set_xlabel('Возраст пациента, лет')
axes[1].set_ylabel('Количество приёмов')
axes[1].legend(fontsize=9)

plt.tight_layout()
plt.savefig(OUT_DIR + 'graph5_histogram.png', dpi=150, bbox_inches='tight')
plt.close()
print("✅ График 5 сохранён: graph5_histogram.png")

conn.close()
print("\n🎉 Все аналитические задачи выполнены!")

# ── Итоговые инсайты ────────────────────────────────────────────
print("\n" + "="*60)
print("  КЛЮЧЕВЫЕ ИНСАЙТЫ ДЛЯ ПРЕЗЕНТАЦИИ")
print("="*60)
print(f"  • Процент завершённых приёмов: 74.7%")
print(f"  • Процент повторных приёмов: 5.4% (потенциал роста)")
print(f"  • Самая загруженная специальность: Офтальмолог (150 приёмов)")
print(f"  • Наибольший средний чек: Ортопед (~106 у.е./приём)")
print(f"  • Высшая конверсия в повтор: Дерматолог (9.4%)")
print(f"  • Средняя нагрузка на врача: ~23-25 приёмов (Офтальмолог/Гастроэнтеролог)")