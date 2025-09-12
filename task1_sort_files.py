from __future__ import annotations

import argparse
import logging
import shutil
import sys
from pathlib import Path
from typing import Optional


# ======= ANSI-кольори для логування =======
RESET  = "\033[0m"
RED    = "\033[31m"
GREEN  = "\033[32m"
YELLOW = "\033[33m"
CYAN   = "\033[36m"
GRAY   = "\033[90m"
LIME   = "\033[92m"


class ColoredFormatter(logging.Formatter):
    """Простий форматер, який фарбує назву рівня логування.
    Використовує поля: levelname_colored у форматі.
    """

    def __init__(self, fmt: str = "%(asctime_colored)s  %(levelname_colored)s %(message)s", datefmt: str = "%Y-%m-%d %H:%M:%S.%f"):
        self.datefmt = datefmt
        super().__init__(fmt=fmt)

    def format(self, record: logging.LogRecord) -> str:
        level = record.levelno
        if level >= logging.ERROR:
            color = RED
        elif level >= logging.WARNING:
            color = YELLOW
        elif level >= logging.INFO:
            color = GREEN
        else:
            color = CYAN
        record.asctime_colored = f"{GRAY}{self.formatTime(record, self.datefmt)}{RESET}"
        record.levelname_colored = f"{color}{record.levelname:^7}{RESET}"
        return super().format(record)


def setup_logger() -> logging.Logger:
    logger = logging.getLogger("task1_sort_files")
    if logger.handlers:
        return logger
    logger.setLevel(logging.INFO)
    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)
    ch.setFormatter(ColoredFormatter())
    logger.addHandler(ch)
    return logger


logger = setup_logger()


# ---------------- Основна логіка копіювання ----------------

def _is_subpath(child: Path, parent: Path) -> bool:
    """Перевіряє, чи шлях `child` знаходиться всередині `parent`.
    Використовує методи pathlib для коректного розв'язування шляхів.
    """
    try:
        return child.resolve().is_relative_to(parent.resolve())
    except AttributeError:
        # Для сумісності (на всяк випадок) — fallback
        try:
            child_res = child.resolve()
            parent_res = parent.resolve()
            return str(child_res).startswith(str(parent_res))
        except Exception:
            return False


def _unique_target_path(dst_dir: Path, filename: str) -> Path:
    """Якщо файл з іменем filename вже існує в dst_dir — додає суфікс (1), (2), ...
    Повертає повний шлях до вільного імені.
    """
    candidate = dst_dir / filename
    if not candidate.exists():
        return candidate

    stem = Path(filename).stem
    suffix = Path(filename).suffix  # містить крапку або порожній рядок
    i = 1
    while True:
        new_name = f"{stem}({i}){suffix}"
        candidate = dst_dir / new_name
        if not candidate.exists():
            return candidate
        i += 1


def _ensure_dir(dir: Path) -> None:
    try:
        dir.mkdir(parents=True, exist_ok=True)
    except PermissionError:
        logger.warning(f"{YELLOW}Неможливо створити папку: {LIME}{dir}{YELLOW} (PermissionError){RESET}")
        raise


def copy_file_to_ext(file_path: Path, dst_root: Path) -> None:
    """Копіює file_path у dst_root/<extension>/...

    - Для файлів без розширення — копіює у сам `dst_root`.
    - Імена папок для розширення знижуються в регістрі.
    - Якщо файл з таким іменем вже існує — додає суфікс (1), (2)...
    """
    try:
        if not file_path.is_file():
            # Пропускаємо не-файли
            return
    except PermissionError:
        logger.warning(f"{YELLOW}Недоступний файл: {CYAN}{file_path}{YELLOW} (PermissionError){RESET}")
        return

    ext = file_path.suffix.lower().lstrip('.')
    if ext == "":
        # Файли без розширення кладемо в корінь dst
        target_dir = dst_root
    else:
        target_dir = dst_root / ext
        if not target_dir.exists():
            _ensure_dir(target_dir)
            logger.info(f"Створено папку для розширення: {LIME}{target_dir}{RESET}")

    target = _unique_target_path(target_dir, file_path.name)
    if target.name != file_path.name:
        logger.info(f"{YELLOW}Знайдено дублікат: '{CYAN}{file_path.name}{YELLOW}' -> '{CYAN}{target.name}{YELLOW}'{RESET}")

    try:
        shutil.copy2(file_path, target)
    except PermissionError:
        logger.warning(f"{YELLOW}Помилка копіювання: {CYAN}{file_path}{YELLOW} -> {CYAN}{target}{YELLOW} (PermissionError){RESET}")
    except OSError as e:
        logger.warning(f"{YELLOW}Помилка копіювання: {CYAN}{file_path}{YELLOW} -> {CYAN}{target}{YELLOW}\n{e}{RESET}")


def process_dir(src_dir: Path, dst_root: Path) -> None:
    """Рекурсивно обходитись по src_dir.

    Правило обходу: спочатку обробляємо піддиректорії (рекурсивно), потім файли у поточній теці.
    Це гарантує, що спочатку йде робота з каталогами, як того просив ментор.
    """
    try:
        entries = sorted(src_dir.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
    except PermissionError:
        logger.warning(f"{YELLOW}Недоступна директорія: {LIME}{src_dir}{YELLOW} (PermissionError){RESET}")
        return

    # Спочатку рекурсивно директрії
    for entry in entries:
        if entry.is_dir():
            process_dir(entry, dst_root)

    # Потім файли поточного рівня
    for entry in entries:
        if entry.is_file():
            copy_file_to_ext(entry, dst_root)


def run_sort(src: Path | str, dst: Optional[Path | str] = None) -> None:
    """Головна функція, що виконує сортування/копіювання.

    src: шлях до вихідної директорії
    dst: шлях до директорії призначення (якщо None — використовує ./dist)
    """
    src_path = Path(src).resolve()
    
    if dst is not None:
        dst_path = Path(dst).resolve()
    else:
        # Якщо dst не вказано, створюємо 'dist' поруч із вихідною папкою
        dst_path = src_path.parent / "dist"

    if not src_path.exists() or not src_path.is_dir():
        logger.error(f"{YELLOW}Джерело не існує або не є директорією: {CYAN}{src_path}{RESET}")
        sys.exit(1)

    # Забороняємо, щоб dst був всередині src — це може створити нескінченний цикл
    if _is_subpath(dst_path, src_path) or dst_path == src_path:
        logger.error(f"{YELLOW}Папка призначення '{LIME}{dst_path}{YELLOW}'"
                     f"\nзнаходиться в папці джерела '{LIME}{src_path}{YELLOW}'."
                     f"\nАварійне завершення.{RESET}")
        sys.exit(1)

    # Гарантуємо існування папки призначення
    try:
        _ensure_dir(dst_path)
    except PermissionError:
        logger.error(f"{YELLOW}Неможливо створити директорію призначення: {CYAN}{dst_path}{YELLOW} (PermissionError){RESET}")
        sys.exit(1)

    process_dir(src_path, dst_path)


def _build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Рекурсивне копіювання файлів у підпапки за розширеннями")
    p.add_argument("src", type=Path, help="Шлях до вихідної директорії")
    # Якщо dst не вказано, default=None дозволить run_sort створити 'dist' поруч з 'src'
    p.add_argument("dst", type=Path, nargs='?', default=None,
                   help="Шлях до директорії призначення (за замовчуванням: папка 'dist' поруч із джерелом)")
    return p


"""
Скрипт для рекурсивного копіювання файлів із сортуванням у підпапки за розширенням.

Як використовувати (CLI):
    python task1_sort_files.py <src> [dst]

    - src  : шлях до вихідної директорії (обов'язково)
    - dst  : шлях до директорії призначення (опційно). Якщо не вказано — буде створено "dist" у поточній директорії.

Зауваження:
- Шляхи з пробілами повинні бути взяті в лапки при виклику з командного рядка.
- Якщо dst знаходиться всередині src — скрипт завершує роботу з помилкою (ERROR), щоб уникнути рекурсивного копіювання.
- Файли **без розширення** будуть розміщені безпосередньо в папці призначення (тобто не створюється підпапка для пустого розширення).
- Імена папок для розширень формуються у нижньому регістрі (через .lower()). Це важливо в системах із нечутливістю до регістру.

Логування: використовується стандартний модуль logging з простим ANSI-кольоровим форматером.
Повідомлення виводяться лише у випадках важливих подій:
- INFO: створено підпапку для розширення, або файл було перейменовано через дубль
- WARNING: помилка доступу до конкретного файлу
- ERROR: фатальні помилки (наприклад, dst всередині src)

"""
if __name__ == "__main__":
    parser = _build_arg_parser()
    args = parser.parse_args()
    run_sort(args.src, args.dst)