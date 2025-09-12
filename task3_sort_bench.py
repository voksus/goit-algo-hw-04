from __future__ import annotations

import random as rnd
import threading
import time
import timeit
from typing import Callable, List, Sequence, Tuple, Dict

# ======= ANSI-кольори для логування =======
CLEAN  = "\033[A\033[K"
RESET  = "\033[0m"
BOLD   = "\033[1m"
DIM    = "\033[2m"
ITALIC = "\033[3m"
RED    = "\033[31m"
GREEN  = "\033[32m"
YELLOW = "\033[33m"
BLUE   = "\033[34m"
PURPLE = "\033[35m"
CYAN   = "\033[36m"
GRAY   = "\033[90m"

# ===================== Конфігурація тесту =====================
TEST_VALUES_NUMBER = [1_000, 2_000, 5_000]
REPEATS_NUMBER = 10

# Очищаємо консоль перед запуском
print("\033[H\033[J", end="")


# --------------------
# АЛГОРИТМИ СОРТУВАННЯ
# --------------------
# Власні реалізації ::
# --------------------
def insertion_sort(a: List[int]) -> None:
    """
    Проста реалізація сортування вставками (insertion sort). Працює 'in-place'.
    Складність: O(n^2).
    """
    for i in range(1, len(a)):
        key = a[i]
        j = i - 1
        while j >= 0 and a[j] > key:
            a[j + 1] = a[j]
            j -= 1
        a[j + 1] = key

def merge_sort(a: List[int]) -> None:
    """
    Реалізація рекурсивного сортування злиттям (merge sort).

    Ця реалізація не створює нових списків (in-place), і працює з допомогою тимчасового буфера під час злиття.
    Складність: O(n log n) за час, O(n) додаткової пам'яті.
    """
    n = len(a)
    if n <= 1:
        return

    temp = [0] * n

    def _merge(left: int, mid: int, right: int) -> None:
        i, j, k = left, mid, left
        while i < mid and j < right:
            if a[i] <= a[j]:
                temp[k] = a[i]
                i += 1
            else:
                temp[k] = a[j]
                j += 1
            k += 1
        while i < mid:
            temp[k] = a[i]
            i += 1
            k += 1
        while j < right:
            temp[k] = a[j]
            j += 1
            k += 1
        for idx in range(left, right):
            a[idx] = temp[idx]

    def _merge_sort(left: int, right: int) -> None:
        if right - left <= 1:
            return
        mid = (left + right) // 2
        _merge_sort(left, mid)
        _merge_sort(mid, right)
        _merge(left, mid, right)

    _merge_sort(0, n)


# -----------------------
# Вбудовані реалізації ::
# -----------------------
def timsort_list_sort(a: List[int]) -> None:
    """ Обгортка для вбудованого <u><список>.`sort()`</u> (Timsort). """
    a.sort()

def timsort_sorted_list(a: List[int]) -> None:
    """ Обгортка для вбудованого <u>`sorted(<список>)`</u> (Timsort). """
    sorted(a)


# ---------------------------
# Генератори тестових наборів
# ---------------------------
def gen_reversed(N: int) -> List[int]:
    """Відсортовані у зворотньому порядку"""
    return list(range(N - 1, -1, -1))

def gen_random_unique(N: int) -> List[int]:
    """Унікальні випадкові числа"""
    l = list(range(N))
    rnd.shuffle(l)
    return l

def gen_with_duplicates(N: int, distinct: int | None = None) -> List[int]: # числа з дублікатами
    if distinct is None:
        distinct = max(1, N // 10)
    return [rnd.randrange(distinct) for _ in range(N)]

def gen_nearly_sorted(N: int, swaps: int | None = None) -> List[int]: # майже відсортовані числа
    a = list(range(N))
    if swaps is None:
        swaps = max(1, N // 20)
    for _ in range(swaps):
        i = rnd.randrange(N)
        j = rnd.randrange(N)
        a[i], a[j] = a[j], a[i]
    return a

def gen_sorted(N: int) -> List[int]:
    """Відсортовані числа"""
    return list(range(N))


# -----------------------
# Вимір часу через timeit
# -----------------------
def measure_with_timeit(algorithm: Callable[[List[int]], None], base_data: Sequence[int]) -> Tuple[float, float, float]:
    """
    Вимірює час виконання алгоритму на копіях base_data repeats разів за допомогою `timeit`.

    Повертає (avg, min, max) у секундах.
    """
    # Замикання значень у lambda, щоб кожен замір мав власну копію даних
    timer = timeit.Timer(lambda alg=algorithm, data=base_data: alg(list(data)))
    times = timer.repeat(repeat=REPEATS_NUMBER, number=1)
    avg = round(sum(times) / len(times), 6)
    return avg, round(min(times), 6), round(max(times), 6)


# ------------------------
# Вивід у форматі Markdown
# ------------------------
def print_markdown_table(results: List[Dict[str, object]]) -> None:
    headers = ["Algorithm             ","Data type       ","N values ","Avg time (s)","Min time (s)","Max time (s)"]
    print(f"\n| {' | '.join(f'{CYAN}{h}{RESET}' for h in headers)} |")
    print(  f"|------------------------|------------------|-----------|--------------|--------------|--------------|")
    # Генеруємо розділювач динамічно на основі довжини заголовків
    # print("|" + "|".join(['-' * (len(h) + 2) for h in headers]) + "|")
    tmp = 0
    for r in results:
        _avg = f"{r['avg']:.6f}" if r['avg'] is not None else "-        "
        _min = f"{r['min']:.6f}" if r['min'] is not None else "-        "
        _max = f"{r['max']:.6f}" if r['max'] is not None else "-        "
        print(f"| {GREEN + BOLD}{r['algorithm']:22}{RESET} | {GREEN + DIM}{r['data_type']:16}{RESET} "
              f"| {BLUE}{(DIM + '...' if r['N'] == tmp else BOLD + f"{r['N']:,}"):<13}{RESET} "
              f"| {BOLD}{_avg[:-3]}{RESET}{DIM}{_avg[-3:]:7}{RESET} "
              f"| {BOLD}{_min[:-3]}{RESET}{DIM}{_min[-3:]:7}{RESET} "
              f"| {BOLD}{_max[:-3]}{RESET}{DIM}{_max[-3:]:7}{RESET} |")
        tmp = r['N']


# --------------------------------------------
# Типи вхідних даних, які потрібно порівнювати
def data_types():
    return [
        ("Reversed"         , gen_reversed),
        ("Random & Unique"  , gen_random_unique),
        ("W/Duplicates"     , gen_with_duplicates),
        ("Nearly Sorted"    , gen_nearly_sorted),
        ("Sorted"           , gen_sorted),
    ]

# -----------------------------------
# Алгоритми сортування для порівняння
def algorithms():
    return [
        ("Insertion"              , insertion_sort),
        ("Merge"                  , merge_sort),
        ("Timsort 'list.sort()'"  , timsort_list_sort),
        ("Timsort 'sorted(list)'" , timsort_sorted_list),
    ]


# --------------------------
# Головний метод для запуску
# --------------------------
def main() -> None:

    start = time.perf_counter()
    results: List[Dict[str, object]] = []

    print(f"{RED + BOLD}# Починаємо бенчмарк. {DIM}Будь ласка, зачекай — це може зайняти певний час для деяких значень N...{RESET}\n")

    for N in TEST_VALUES_NUMBER:
        print(f"{PURPLE + BOLD}## Кількість елементів списку N = {N:,}. Кількість ітерацій = {REPEATS_NUMBER:,}. -----------------{RESET}\n")
        for dtype_name, gen in data_types():
            base_data = gen(N)
            print(f"  {YELLOW}### Генеруємо: {dtype_name} {DIM}(N={N}) :{RESET}", flush=True)
            for alg_name, alg_func in algorithms():
                print(f"{GRAY + ITALIC}--> Виконую заміри для алгоритмів ...{RESET}")
                _avg, _min, _max = measure_with_timeit(alg_func, base_data)
                results.append({
                    "algorithm": alg_name,
                    "data_type": dtype_name,
                    "N": N,
                    "avg": _avg,
                    "min": _min,
                    "max": _max,
                })
                print(CLEAN +
                      f"    - {alg_name:22s} {GRAY}╍{RESET}  {BOLD}Avg{RESET} = {_avg:.6f}s"
                      f"   {BOLD}Min{RESET} = {_min:.6f}s   {BOLD}Max{RESET} = {_max:.6f}s", flush=True)
            print()

    print(f"\n{RED + BOLD}# Бенчмарк завершено. Результати:{RESET}")
    print_markdown_table(results)
    end = time.perf_counter()
    print(f"\n{GRAY}> ### Загальний час виконання:  {int(end-start) // 60}хв. {int(end-start) % 60}сек. ({end - start:.2f} сек.){RESET}\n")


# Простий і читабельний скрипт для порівняння трьох алгоритмів сортування власної і вбудованої реалізації:
#  - Сортування вставками : insertion sort, 'in-place' (результат у тому ж списку)
#  - Сортування злиттям   : merge sort, теж реалізовано як 'in-place'
#  - Вбудований Timsort   : два окремих замірювання, застосовано '<список>.sort()' і також 'sorted(<список>)'
#                           ходить легенда, що хоча це одне і те ж, але в різних випадках чомусь працює по-різному 😏
# Заміри робляться через модуль `timeit`.
# Перед бенчмарком кожен список копіюється, щоб не впливати на наступні заміри.
if __name__ == "__main__":
    """
    Параметри перед запуском:
    - TEST_VALUES_NUMBER : список розмірів тестових наборів (за замовчуванням [1000, 2000, 5000])
    - REPEATS_NUMBER     : кількість повторів для `timeit`  (за замовчуванням 10)

    Примітка: insertion_sort повільний для великих n. Якщо хочеш, зменш sizes.
    """
    
    # --------------------------------------------
    # За бажанням, конфігурацію можна змінити тут:
    # --------------------------------------------
    # TEST_VALUES_NUMBER = [1_000, 3_000, 5_000, 10_000]
    # REPEATS_NUMBER = 20

    main()
