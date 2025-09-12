"""
Реалізація фракталу "Сніжинка Коха".

Основні рішення:
- Обчислюємо всі відрізки рекурсивно (без відмальовування) як список сегментів.
- Основна візуалізація — через matplotlib (LineCollection + FuncAnimation) для швидшого відображення.
- Варіант з turtle залишено у вигляді закоментованої функції для тестів/демонстрації.
- Базова довжина сегмента = 243 (3**5). За замовчуванням depth = 3.
- Якщо depth > 6 — буде підтвердження через input() з підрахунком кількості ребер (3 * 4**depth).

Примітки по запуску:
Потрібен matplotlib (зазвичай встановлений у наукових середовищах). Якщо його немає — з'явиться повідомлення
про необхідність встановити.
"""

import math as m
import time
from typing import List, Tuple

# Очищаємо консоль перед запуском
print("\033[H\033[J", end="")

# matplotlib використовується для швидкої і приємної візуалізації
try:
    import matplotlib.pyplot as plt
    from matplotlib.collections import LineCollection
    from matplotlib.animation import FuncAnimation
except Exception as e:
    print("Помилка імпорту matplotlib:", e)
    print("Встановіть matplotlib (в терміналі: pip install matplotlib) або використайте turtle-варіант.")
    raise

Point = complex
Segment = Tuple[Point, Point]


def is_depth_ok(depth: int) -> bool:
    if depth < 1:
        print("Глибина рекурсії має бути не менше 1")
        return False
    if depth > 8:
        print("Глибина рекурсії занадто велика (максимум 8).")
        return False
    return True


def _koch_generator_recursive(start_pos: Point, angle: float, length: float, depth: int) -> Tuple[Point, List[Segment]]:
    """Рекурсивно генерує сегменти для кривої Коха за принципом "черепашки".

    Приймає стартову позицію, кут, довжину та глибину.
    Повертає кінцеву позицію та список згенерованих сегментів.
    """
    if depth == 0:
        # Аналог turtle.forward(length)
        end_pos = start_pos + length * complex(m.cos(angle), m.sin(angle))
        return end_pos, [(start_pos, end_pos)]

    segs: List[Segment] = []
    current_pos = start_pos
    segment_len = length / 3.0

    # 1. Перший відрізок
    current_pos, new_segs = _koch_generator_recursive(current_pos, angle, segment_len, depth - 1)
    segs.extend(new_segs)

    # 2. Поворот ліворуч на 60 градусів і другий відрізок
    angle += m.pi / 3  # left(60)
    current_pos, new_segs = _koch_generator_recursive(current_pos, angle, segment_len, depth - 1)
    segs.extend(new_segs)

    # 3. Поворот праворуч на 120 градусів і третій відрізок
    angle -= 2 * m.pi / 3  # right(120)
    current_pos, new_segs = _koch_generator_recursive(current_pos, angle, segment_len, depth - 1)
    segs.extend(new_segs)

    # 4. Поворот ліворуч на 60 градусів і четвертий відрізок
    angle += m.pi / 3  # left(60)
    current_pos, new_segs = _koch_generator_recursive(current_pos, angle, segment_len, depth - 1)
    segs.extend(new_segs)

    return current_pos, segs


def snowflake_segments(depth: int) -> List[Segment]:
    """
    Повертає сегменти для усієї сніжинки (три сторони трикутника).

    Ініціалізує початкові точки трикутника і послідовно викликає
    генератор для кожної сторони, імітуючи рух "черепашки" по периметру.
    """
    side = 243.0   # Базова довжина сторони сніжинки
    h = side * m.sqrt(3) / 2.0
    p1 = complex(-side / 2.0, -h / 3.0)
    # p2 = complex(side / 2.0, -h / 3.0)
    # p3 = complex(0.0, 2.0 * h / 3.0)

    all_segs: List[Segment] = []
    
    # Початковий стан "черепашки": позиція p1, напрямок вздовж осі X (0 радіан)
    current_pos = p1
    current_angle = 0.0

    # Генеруємо 3 сторони сніжинки
    for _ in range(3):
        # Генеруємо одну велику сторону кривої Коха
        end_pos, new_segs = _koch_generator_recursive(current_pos, current_angle, side, depth)
        all_segs.extend(new_segs)
        
        # Оновлюємо позицію та робимо поворот для наступної сторони
        current_pos = end_pos
        current_angle -= 2 * m.pi / 3  # right(120)

    return all_segs


def segments_to_lines(segs: List[Segment]) -> List[List[Tuple[float, float]]]:
    return [[(s[0].real, s[0].imag), (s[1].real, s[1].imag)] for s in segs]


def animate_with_mpl(depth: int) -> None:
    segs = snowflake_segments(depth)
    total = len(segs)
    if total == 0:
        print("Немає сегментів для відображення.")
        return

    lines = segments_to_lines(segs)

    fig, ax = plt.subplots(figsize=(8, 8))
    coll = LineCollection([], linewidths=0.8)
    ax.add_collection(coll)

    xs = [pt[0] for line in lines for pt in line]
    ys = [pt[1] for line in lines for pt in line]
    minx, maxx = min(xs), max(xs)
    miny, maxy = min(ys), max(ys)
    dx = maxx - minx
    dy = maxy - miny
    padx = dx * 0.05 if dx != 0 else 1.0
    pady = dy * 0.05 if dy != 0 else 1.0
    ax.set_xlim(minx - padx, maxx + padx)
    ax.set_ylim(miny - pady, maxy + pady)
    ax.set_aspect('equal')
    ax.axis('off')

    max_frames = 300
    chunk_size = max(1, total // max_frames)
    frame_indices = list(range(chunk_size, total + 1, chunk_size))
    if frame_indices[-1] != total:
        frame_indices.append(total)

    title = ax.text(0.5, 1.02, '', transform=ax.transAxes, ha='center')

    def update(n_segments: int):
        coll.set_segments(lines[:n_segments])
        title.set_text(f'Koch snowflake — depth={depth}   segments={n_segments}/{total}')
        return coll, title

    anim = FuncAnimation(fig, update, frames=frame_indices, interval=30, blit=False, repeat=False)
    plt.show()


# -----------------------------------------------
# MatPlotLib-версія (складна, рекурсивна, швидка)
# -----------------------------------------------

def draw_with_mpl(depth: int = 3):
    if not is_depth_ok(depth):
        return
    if depth > 6:
        total_edges = 3 * (4 ** depth)
        ans = input(f"З глибиною рекурсії {depth} сніжинка матиме аж {total_edges:,} ребер.\n"
                    f"Це може тривати трохи довше. Бажаєте продовжити? (Y/N): ")
        print("\033[H\033[J", end="")
        if ans.strip().lower() not in ('y', 'yes'):
            print("Скасовано. Вкажіть меншу глибину.")
            return
    animate_with_mpl(depth=depth)


# --------------------------------------------
# Turtle-версія (проста, рекурсивна, повільна)
# --------------------------------------------

def draw_with_turtle(depth: int, side_length: float = 243.0):
    if depth < 1:
        print("Глибина рекурсії має бути не менше 1")
        return
    if depth > 6:
        total_edges = 3 * (4 ** depth)
        ans = input(f"З глибиною рекурсії {depth} сніжинка матиме аж {total_edges:,} ребер.\n"
                    f"Це може довго тривати. Бажаєте продовжити? (Y/N): ")
        if ans.strip().lower() not in ('y', 'yes'):
            print("Скасовано. Вкажіть меншу глибину.")
            return

    import turtle

    def koch_t(turtle_obj, order: int, length: float):
        if order == 0:
            turtle_obj.forward(length)
            return
        koch_t(turtle_obj, order - 1, length / 3.0)
        turtle_obj.left(60)
        koch_t(turtle_obj, order - 1, length / 3.0)
        turtle_obj.right(120)
        koch_t(turtle_obj, order - 1, length / 3.0)
        turtle_obj.left(60)
        koch_t(turtle_obj, order - 1, length / 3.0)

    screen = turtle.Screen()
    screen.setup(width=900, height=900)
    screen.bgcolor('black')
    t = turtle.Turtle()
    t.speed(0)
    t.shape('circle')
    t.color('#6699CC', '#003366')

    # Центруємо сніжинку: стартова точка лівий нижній кут сторони
    start_x = round(m.cos(m.pi / 6 * 5) * side_length / 1.8, 8)
    start_y = round(m.sin(m.pi / 6 * 5) * side_length / 1.8, 8)

    t.penup()
    t.goto(start_x, start_y)
    t.setheading(0)  # дивимось вправо
    t.pendown()      # тільки один раз

    t.begin_fill()
    for _ in range(3):
        koch_t(t, depth, side_length)
        t.right(120)
    t.end_fill()

    t.penup()
    time.sleep(1)
    t.hideturtle()
    turtle.done()


if __name__ == '__main__':
    """
    Глибину рекурсії для turtle-версії можна задати в діапазоні 1..6, але вже на значенні 5
    буде відчуватись дратівливе сповільнення анімації.
    Для MatPlotLib-версії можна задати в діапазоні 1..8, але вже при глибині 6 анімація буде
    промальовуватись з помітним зповільненням наближаючись до кінця траекторії через велику
    накопичувальну кількість сегментів.

    Довжина `side_length` (актуально для черепашки) пропонується в значеннях, кратних ступеням трійки.
    Оптимально 243 (3^5) або 729 (3^6). Але це естетика. В дійсності можна обрати будь-яку
    величину для сніжинки.
    """
    depth = 6

    # За замовчуванням запускаємо варіант з MatPlotLib (швидший)
    draw_with_mpl(depth)

    # Якщо хочеш подивитись turtle-варіант — розкоментуй нижче
    # draw_with_turtle(depth, side_length=729)