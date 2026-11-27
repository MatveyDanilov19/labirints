"""Консольная утилита для генерации и решения лабиринтов."""

import argparse
import sys
from typing import List, Optional
from maze import Grid, Maze
from utils import (
    generate_maze_gif,
    load_maze_image,
    load_maze_txt,
    save_maze_image,
    save_maze_txt,
)


def _load_any(filepath: str, cell_size: Optional[int] = None) -> Grid:
    """
    Определяет формат входного файла по расширению и загружает матрицу.

    Args:
        filepath: Путь к файлу (.txt, .png, .jpg, .jpeg).
        cell_size: Размер клетки в пикселях (для изображений).

    Returns:
        Двумерный массив символов лабиринта.
    """
    if filepath.lower().endswith((".png", ".jpg", ".jpeg")):
        return load_maze_image(filepath, cell_size=cell_size)
    return load_maze_txt(filepath)


def _save_any(
    grid: Grid,
    filepath: str,
    cell_size: int = 12,
    path: Optional[List[List[int]]] = None,
) -> None:
    """
    Сохраняет матрицу лабиринта в изображение или текстовый файл.

    Args:
        grid: Двумерный массив символов лабиринта.
        filepath: Путь к выходному файлу (.txt, .png, .jpg, .jpeg).
        cell_size: Размер клетки в пикселях (для изображений).
        path: Список координат найденного пути [[row, col], ...].
    """
    if filepath.lower().endswith((".png", ".jpg", ".jpeg")):
        save_maze_image(grid, filepath, cell_size=cell_size, path=path)
    else:
        save_maze_txt(grid, filepath)


def _build_parser() -> argparse.ArgumentParser:
    """Создает и настраивает парсер аргументов командной строки."""
    parser = argparse.ArgumentParser(
        description=(
            "Генератор (алгоритм Эллера) и решатель (Jump Point Search) "
            "лабиринтов."
        )
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # Команда: generate
    gen_parser = subparsers.add_parser(
        "generate", help="Сгенерировать новый лабиринт"
    )
    gen_parser.add_argument(
        "-H", "--height", type=int, default=15, help="Высота в ячейках"
    )
    gen_parser.add_argument(
        "-W", "--width", type=int, default=15, help="Ширина в ячейках"
    )
    gen_parser.add_argument(
        "-o", "--output", required=True, help="Выходной файл (.txt/.png/.jpg)"
    )
    gen_parser.add_argument(
        "--cell-size", type=int, default=12, help="Размер клетки в пикселях"
    )
    gen_parser.add_argument(
        "--seed", type=int, default=None, help="Seed генератора"
    )
    gen_parser.add_argument(
        "--solve", action="store_true", help="Сразу решить и отрисовать путь"
    )

    # Команда: solve
    solve_parser = subparsers.add_parser(
        "solve", help="Решить существующий лабиринт"
    )
    solve_parser.add_argument(
        "-i", "--input", required=True, help="Входной файл (.txt/.png/.jpg)"
    )
    solve_parser.add_argument(
        "-o", "--output", help="Файл для сохранения результата"
    )
    solve_parser.add_argument(
        "--cell-size", type=int, default=None, help="Размер клетки в пикселях"
    )
    solve_parser.add_argument(
        "--print-path", action="store_true", help="Вывести путь в консоль"
    )

    # Команда: gif
    gif_parser = subparsers.add_parser(
        "gif", help="Создать GIF-анимацию генерации и решения"
    )
    gif_parser.add_argument(
        "-H", "--height", type=int, default=12, help="Высота в ячейках"
    )
    gif_parser.add_argument(
        "-W", "--width", type=int, default=12, help="Ширина в ячейках"
    )
    gif_parser.add_argument(
        "-o", "--output", default="maze.gif", help="Выходной GIF-файл"
    )
    gif_parser.add_argument(
        "--cell-size", type=int, default=12, help="Размер клетки в пикселях"
    )
    gif_parser.add_argument(
        "--seed", type=int, default=None, help="Seed генератора"
    )

    return parser


def _cmd_generate(args: argparse.Namespace) -> None:
    """Выполняет команду генерации лабиринта."""
    maze = Maze(height=args.height, width=args.width, seed=args.seed)
    path = maze.solve_maze() if args.solve else None
    _save_any(maze.list_maze, args.output, cell_size=args.cell_size, path=path)
    print(f"Лабиринт ({args.height}x{args.width}) сохранен в '{args.output}'.")
    if path:
        print(f"Путь найден! Длина: {len(path)} шагов.")


def _cmd_solve(args: argparse.Namespace) -> None:
    """Выполняет команду загрузки и решения лабиринта."""
    grid = _load_any(args.input, cell_size=args.cell_size)
    maze = Maze(height=1, width=1, grid=grid)
    path = maze.solve_maze()
    if not path:
        print("Путь от начала до конца не найден.")
        sys.exit(1)

    print(f"Путь найден! Длина: {len(path)} шагов.")
    if args.print_path:
        print("Путь [row, col]:", " -> ".join(map(str, path)))

    if args.output:
        out_cell_size = args.cell_size if args.cell_size else 12
        _save_any(
            maze.list_maze, args.output, cell_size=out_cell_size, path=path
        )
        print(f"Решение сохранено в '{args.output}'.")


def _cmd_gif(args: argparse.Namespace) -> None:
    """Выполняет команду создания GIF-анимации."""
    print("Генерация GIF-анимации...")
    generate_maze_gif(
        height=args.height,
        width=args.width,
        filepath=args.output,
        cell_size=args.cell_size,
        seed=args.seed,
    )
    print(f"GIF сохранен в '{args.output}'.")


def main() -> None:
    """Точка входа CLI: разбор аргументов и запуск выбранной команды."""
    parser = _build_parser()
    args = parser.parse_args()

    try:
        if args.command == "generate":
            _cmd_generate(args)
        elif args.command == "solve":
            _cmd_solve(args)
        elif args.command == "gif":
            _cmd_gif(args)
    except (OSError, ValueError) as exc:
        print(f"Ошибка: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
