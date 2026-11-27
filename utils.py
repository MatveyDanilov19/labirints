"""Функции сохранения, загрузки и визуализации лабиринта (TXT/PNG/JPG/GIF)."""

from typing import List, Optional, Set, Tuple
from PIL import Image, ImageDraw
from maze import PATH, WALL, Grid, Maze

COLOR_WALL = (30, 30, 35)
COLOR_PATH = (245, 245, 245)
COLOR_VISITED = (173, 216, 230)
COLOR_SOLUTION = (220, 50, 50)
COLOR_START = (46, 204, 113)
COLOR_END = (52, 152, 219)


def save_maze_txt(grid: Grid, filepath: str) -> None:
    """
    Сохраняет матрицу лабиринта ('0' — стена, '1' — проход) в текстовый файл.

    Args:
        grid: Двумерный массив символов лабиринта.
        filepath: Путь к выходному текстовому файлу.
    """
    with open(filepath, "w", encoding="utf-8") as file:
        for row in grid:
            file.write("".join(row) + "\n")


def load_maze_txt(filepath: str) -> Grid:
    """
    Загружает лабиринт из текстового файла.

    Args:
        filepath: Путь к текстовому файлу лабиринта.

    Returns:
        Двумерный массив символов ('0' и '1').
    """
    grid: Grid = []
    with open(filepath, "r", encoding="utf-8") as file:
        for line in file:
            stripped = line.rstrip("\r\n")
            if not stripped:
                continue
            row = [WALL if ch in ("0", "#", "█") else PATH for ch in stripped]
            grid.append(row)

    if not grid:
        raise ValueError("Текстовый файл лабиринта пуст.")
    row_len = len(next(iter(grid)))
    if any(len(r) != row_len for r in grid):
        raise ValueError("Некорректный формат файла: строки разной длины.")
    return grid


def _draw_cell(
    draw: ImageDraw.ImageDraw,
    row: int,
    col: int,
    cell_size: int,
    color: Tuple[int, int, int],
) -> None:
    """Отрисовывает одну закрашенную клетку лабиринта."""
    x0, y0 = col * cell_size, row * cell_size
    x1, y1 = x0 + cell_size - 1, y0 + cell_size - 1
    draw.rectangle([x0, y0, x1, y1], fill=color)


def _draw_endpoints(
    draw: ImageDraw.ImageDraw, path: List[List[int]], cell_size: int
) -> None:
    """Отмечает начальную и конечную точки пути."""
    start_r, start_c = next(iter(path))
    end_r, end_c = path[-1]
    _draw_cell(draw, start_r, start_c, cell_size, COLOR_START)
    _draw_cell(draw, end_r, end_c, cell_size, COLOR_END)


def _render_frame(
    grid: Grid,
    cell_size: int = 12,
    path: Optional[List[List[int]]] = None,
    visited: Optional[Set[Tuple[int, int]]] = None,
) -> Image.Image:
    """
    Отрисовывает один кадр лабиринта в объект PIL.Image.

    Args:
        grid: Двумерный массив лабиринта.
        cell_size: Размер одной клетки в пикселях.
        path: Список координат найденного пути [[row, col], ...].
        visited: Множество посещенных при поиске координат (row, col).

    Returns:
        Изображение кадра в формате RGB.
    """
    rows = len(grid)
    cols = len(next(iter(grid)))
    img = Image.new("RGB", (cols * cell_size, rows * cell_size), COLOR_PATH)
    draw = ImageDraw.Draw(img)

    path_set: Set[Tuple[int, int]] = (
        set(map(tuple, path)) if path else set()  # type: ignore[arg-type]
    )

    visited_set = visited if visited else set()

    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == WALL:
                _draw_cell(draw, r, c, cell_size, COLOR_WALL)
            elif (r, c) in path_set:
                _draw_cell(draw, r, c, cell_size, COLOR_SOLUTION)
            elif (r, c) in visited_set:
                _draw_cell(draw, r, c, cell_size, COLOR_VISITED)

    if path:
        _draw_endpoints(draw, path, cell_size)

    return img


def save_maze_image(
    grid: Grid,
    filepath: str,
    cell_size: int = 12,
    path: Optional[List[List[int]]] = None,
) -> None:
    """
    Сохраняет лабиринт (и опционально путь решения) в PNG или JPG.

    Args:
        grid: Двумерный массив лабиринта.
        filepath: Путь к выходному файлу (.png, .jpg, .jpeg).
        cell_size: Размер одной клетки в пикселях.
        path: Список координат пути [[row, col], ...].
    """
    img = _render_frame(grid, cell_size=cell_size, path=path)
    if filepath.lower().endswith((".jpg", ".jpeg")):
        img.save(filepath, format="JPEG", quality=95)
    else:
        img.save(filepath, format="PNG")


def _detect_cell_size(img: Image.Image) -> int:
    """Автоматически определяет размер клетки по диагонали от угла (0, 0)."""
    width_px, height_px = img.size
    pixels = img.load()
    limit = min(width_px, height_px)
    for i in range(limit):
        if pixels[i, i] >= 128:
            return i if i > 0 else 1
    return 1


def load_maze_image(filepath: str, cell_size: Optional[int] = None) -> Grid:
    """
    Загружает лабиринт из изображения (PNG/JPG).

    Args:
        filepath: Путь к файлу изображения.
        cell_size: Размер клетки в пикселях (если None — автоопределение).

    Returns:
        Двумерный массив символов ('0' — стена, '1' — проход).
    """
    img = Image.open(filepath).convert("L")
    width_px, height_px = img.size
    pixels = img.load()

    size = cell_size if cell_size is not None else _detect_cell_size(img)
    cols = width_px // size
    rows = height_px // size

    if rows < 3 or cols < 3:
        raise ValueError(
            "Не удалось распознать сетку лабиринта. Укажите --cell-size."
        )

    grid: Grid = []
    for r in range(rows):
        row_data: List[str] = []
        cy = min(r * size + size // 2, height_px - 1)
        for c in range(cols):
            cx = min(c * size + size // 2, width_px - 1)
            row_data.append(WALL if pixels[cx, cy] < 128 else PATH)
        grid.append(row_data)

    return grid


def generate_maze_gif(
    height: int,
    width: int,
    filepath: str,
    cell_size: int = 12,
    seed: Optional[int] = None,
) -> None:
    """
    Создает GIF-анимацию генерации (Эллер) и решения (JPS) лабиринта.

    Args:
        height: Высота лабиринта в логических ячейках.
        width: Ширина лабиринта в логических ячейках.
        filepath: Путь для сохранения итогового GIF-файла.
        cell_size: Размер одной клетки в пикселях.
        seed: Начальное значение генератора случайных чисел.
    """
    maze = Maze(height=height, width=width, seed=seed)
    frames: List[Image.Image] = [
        _render_frame(state, cell_size=cell_size)
        for state in maze.generation_frames
    ]

    for _ in range(5):
        frames.append(frames[-1].copy())

    final_visited: Set[Tuple[int, int]] = set()
    for visited, current_path in maze.solve_maze_steps():
        final_visited = visited
        frames.append(
            _render_frame(
                maze.list_maze,
                cell_size=cell_size,
                path=current_path,
                visited=visited,
            )
        )

    solved_frame = _render_frame(
        maze.list_maze,
        cell_size=cell_size,
        path=maze.list_way,
        visited=final_visited,
    )
    for _ in range(15):
        frames.append(solved_frame.copy())

    first_frame = next(iter(frames))
    first_frame.save(
        filepath,
        save_all=True,
        append_images=frames[1:],
        duration=50,
        loop=0,
    )
