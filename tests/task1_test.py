from __future__ import annotations

import random
import shutil
import sys
from pathlib import Path
from typing import List

# Додаємо батьківську папку до sys.path, щоб імпортувати головний модуль
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# Очищаємо консоль перед запуском
print("\033[H\033[J", end="")

# Імпортуємо метод run_sort з головного модуля 'task1_sort_files.py'.
# Припускається, що цей тест знаходиться в одному пакеті чи в одній папці,
# як і файл головного модуля.
try:
    from task1_sort_files import run_sort
except ImportError as e:
    raise ImportError("Не вдалося імпортувати 'run_sort' з 'task1_sort_files.py'.\n"
                      "Переконайтесь, що тестовий скрипт знаходиться поруч з основним файлом.") from e


# ================= ANSI-кольори для логування =================
RESET  = "\033[0m"
YELLOW = "\033[33m"
CYAN   = "\033[36m"

# ===================== Конфігурація тесту =====================
TESTS_DIR = Path(__file__).parent # Папка, де знаходиться цей скрипт ('tests/')
SRC_DIR   = TESTS_DIR / "source"

# Набір шаблонів назв файлів та розширень (включно з порожнім розширенням)
NAME_TEMPLATES = ["document", "image", "notes", "data", "report", "log", "readme", "script"]
EXTENSIONS     = ["txt", "md", "py", "jpg", "png", "", "pdf", "csv"]

# Максимальна кількість файлів у всьому тесті
MAX_TOTAL_FILES = 8


def _clear_test_dirs() -> None:
    """Очищує весь вміст папки 'tests/', залишаючи лише сам скрипт тесту."""
    # Зберігаємо посилання на цей скрипт, щоб не видалити його
    this_script = Path(__file__).resolve()
    # І також його батьківську папку
    test_dir = this_script.parent

    for item in test_dir.iterdir():
        # Пропускаємо сам скрипт (не видаляємо)
        if item.resolve() == this_script:
            continue

        # Все інше видаляємо
        try:
            shutil.rmtree(item) if item.is_dir() else item.unlink()
        except Exception as e:
            # ... хоча припускаємо, що щось піде не так
            print(f"Не вдалося видалити {item}: {e}")
    print(f"{YELLOW}Папку '{test_dir.name}/' очищено від зайвих папок і файлів.{RESET}")


def _gather_nodes(max_depth: int = 2) -> List[Path]:
    """Генеруємо список шляхів, які будуть директоріями у тестовому дереві.
    Наприклад, для max_depth=2 можливі шляхи: '', 'favs', 'load/favs', 'docs', 'docs/media', ...
    Повертаємо відносні шляхи від SRC_DIR.
    """
    nodes = [Path('.')]
    possible_names = ["docs", "media", "pics", "music", "load", "favs"]

    def _recurse(curr: Path, depth: int):
        # Перевіряємо обмеження глибини
        if depth >= max_depth:
            return
        # Створимо 0..3 підпапок на цьому рівні
        n_sub = random.randint(0, 3)
        for i in range(n_sub):
            name = random.choice(possible_names) #+ str(random.randint(1, 100))
            newp = curr / name
            nodes.append(newp)
            _recurse(newp, depth + 1)

    _recurse(Path('.'), 0)
    return nodes


def _create_files_in_node(node: Path, n_files: int) -> None:
    """
    Створює n_files пустих файлів в указаному каталозі `node`.
    Гарантуємо, що не більше половини файлів матимуть однакове розширення.
    """
    node_full = SRC_DIR / node
    node_full.mkdir(parents=True, exist_ok=True)

    max_same_type = (n_files + 1) // 2
    ext_counts = {}

    for i in range(n_files):
        # вибираємо ім'я та розширення з дотриманням обмеження
        attempts = 0
        while True:
            name = random.choice(NAME_TEMPLATES) + str(random.randint(1, 9))
            ext  = random.choice(EXTENSIONS)
            # перевірка ліміту для даного розширення
            if ext not in ext_counts:
                ext_counts[ext] = 0
            # перевірка кількості файлів з однаковим розширенням.
            if ext_counts[ext] < max_same_type:
                ext_counts[ext] += 1
                break
            attempts += 1
            if attempts > 20:
                # якщо не можемо більше знайти відповідне розширення — робимо без нього
                ext = ''
                break

        filename = f"{name}.{ext}" if ext != "" else name
        fpath = node_full / filename
        # Записуємо невеликий текстовий контент, щоб файл не виглядав порожнім
        fpath.write_text(f"Test file: {filename}")


def create_synthetic_tree(max_depth: int = 2) -> None:
    """Генерує синтетичне дерево у tests/source/ з не більше ніж `MAX_TOTAL_FILES` файлами."""
    nodes = _gather_nodes(max_depth=max_depth)
    # Забираємо root ('.') — він теж може містити файли
    random.shuffle(nodes)

    remaining = MAX_TOTAL_FILES
    for node in nodes:
        if remaining <= 0:
            break
        # Максимально 4 файли на вузол, але не більше ніж залишилось
        n = random.randint(0, min(4, remaining))
        _create_files_in_node(node, n)
        remaining -= n

def ask_yes_no(prompt: str) -> bool:
    answer = input(prompt).strip().lower()
    return answer in ['y', '+', 'д', 'т']

def main(clear_before : bool = False, leave_after : bool = True, dst_name: str = "destination") -> None:
    """Основна функція для запуску синтетичного тесту.

    Створює тестову структуру папок та файлів, запускає на ній скрипт сортування
    та керує очищенням тестових даних до та після виконання.

    Args:
        clear_before (bool): Якщо True, автоматично очищає папки 'source' та 'destination' перед запуском.
        leave_after (bool): Якщо True, залишає тестові папки після виконання для ручної перевірки.
        dst_name (str): Ім'я папки призначення всередині 'tests/'. За замовчуванням 'destination'.
    """
    print("=== Синтетичний тест для task1_sort_files ===")
    # Якщо dst_name не задано, `dst_dir` буде None.
    # Це дозволить `run_sort()`` використати папку 'dist' за замовчуванням.
    dst_dir = TESTS_DIR / dst_name if dst_name is not None else None

    # Перевіряємо існування папок, тільки якщо dst_dir визначено
    if SRC_DIR.exists() or (dst_dir is not None and dst_dir.exists()):
        if clear_before:
            _clear_test_dirs()
        else:
            # Формуємо повідомлення в залежності від того, чи визначено dst_dir
            dst_folder_name = f"'tests/{dst_name}/'" if dst_name else "папку призначення за замовчуванням ('dist/')"
            prompt = (f"{YELLOW}Тестові папки не є пустими.\nБажаєте очистити 'tests/source/' і "
                      f"{dst_folder_name} перед запуском? (Y/N):{RESET} ")
            if ask_yes_no(prompt):
                _clear_test_dirs()

    # Створюємо дерево джерела
    SRC_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Створено тестове дерево у: {CYAN}{SRC_DIR.resolve()}{RESET}")
    create_synthetic_tree(max_depth=2)

    # Викликаємо основний скрипт. Результат буде у папці `dst_dir`
    print(f"Запускаємо скрипт сортування '{YELLOW}run_sort(){RESET}' ...")
    if dst_dir is not None:
        dst_dir.mkdir(parents=True, exist_ok=True)
    run_sort(SRC_DIR, dst_dir)
    print(f"Готово. Перевірте результати у", end='')
    if dst_dir is not None:
        print(f": {CYAN}{dst_dir.resolve()}{RESET}")
    else:
        print(f" папці призначення за замовчуванням '{CYAN}dist/{RESET}'.")

    # Логіка очищення тестових папок
    if leave_after:
        print("Залишаю тести та результати для ручної перевірки.")
    elif ask_yes_no("Бажаєте видалити тестові дані у 'tests/'? (Y/N): "):
        _clear_test_dirs()


# ======================================================= #
#     Запуск тестування скрипта 'task1_sort_files.py'     #
# ======================================================= #
"""
Це синтетичний тест для 'task1_sort_files.py'

Його призначення: створити у папці `tests/source/` ієрархію папок, в кожній від 0 до 8 файлів
з різними розширеннями, потім запустити основний скрипт над цією структурою.

ВАЖЛИВО! Цей скрипт НЕ перевіряє правильність виконання, а лише застосовує на синтетично
створених даних. Після виконання можна перевірити результат у папці призначення.

Під час запуску виконується перевірка тестових папок і пропонується їх очистити перед
виконанням тесту, якщо вони існують. Так само пропонується видалити їх після виконання
тесту. Для автоматичного очищення змініть флаг у методі main().

"""
if __name__ == "__main__":
    # Змінивши атрибут 'clear_before' на False, попередні папки не будуть очищені. Це може
    # бути корисно для збереження попередніх файлів/папок і додавання нових. Але зверніть
    # увагу, що папка призначення теж не буде очищена і нові результати додадуться до старих.
    # Також можна змінити папку призначення, вказавши інший 'dst_name'.
    # ВАЖЛИВО! Якщо 'dst_name' дорівнює None, буде використана папка призначення
    # за замовчуванням 'dist/' відповідно до вимог, але поруч з папкою джерела.
    main(clear_before=True, dst_name="destination")

    """Розкоментуй, щоб очистити папку 'tests/' від сміття"""
    # _clear_test_dirs()
