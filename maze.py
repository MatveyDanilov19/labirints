"""Модуль генерации (Эллер) и решения (Jump Point Search) лабиринтов."""

import heapq
import random
from typing import Dict, Generator, List, Optional, Set, Tuple
from dataclasses import dataclass, field


Grid = List[List[str]]
Point = Tuple[int, int]

WALL = "0"
PATH = "1"


@dataclass
class _SearchState:
    """Хранит состояние поиска пути для алгоритма JPS."""

    end_pt: Point
    open_set: List[Tuple[int, int, Point]] = field(default_factory=list)
    came_from: Dict[Point, Point] = field(default_factory=dict)
    g_score: Dict[Point, int] = field(default_factory=dict)
    closed_set: Set[Point] = field(default_factory=set)


class Maze:
    """Класс для генерации и решения лабиринта."""

    def __init__(
        self,
        height: int,
        width: int,
        grid: Optional[Grid] = None,
        seed: Optional[int] = None,
    ) -> None:
        """
        Инициализирует лабиринт.

        Если grid не передан, генерирует лабиринт по алгоритму Эллера.

        Args:
            height: Высота лабиринта в логических ячейках.
            width: Ширина лабиринта в логических ячейках.
            grid: Готовая матрица лабиринта (из файла или изображения).
            seed: Начальное значение генератора случайных чисел.
        """
        if height < 1 or width < 1:
            raise ValueError("Высота и ширина лабиринта должны быть >= 1.")

        self.height = height
        self.width = width
        self._rng = random.Random(seed)
        self.list_way: List[List[int]] = []
        self.generation_frames: List[Grid] = []

        if grid is not None:
            self.list_maze: Grid = [row[:] for row in grid]
            first_row = next(iter(self.list_maze))
            self.height = (len(self.list_maze) - 1) // 2
            self.width = (len(first_row) - 1) // 2
        else:
            self.list_maze = []
            self._generate_eller()

    def init_base_data(self, row_idx: int) -> List[str]:
        """
        Формирует одну строку базовой сетки лабиринта.

        Args:
            row_idx: Индекс формируемой строки сетки.

        Returns:
            Список символов ('0' — стена, '1' — проход) для строки.
        """
        cols = 2 * self.width + 1
        if row_idx % 2 == 1:
            return [PATH if c % 2 == 1 else WALL for c in range(cols)]
        return [WALL for _ in range(cols)]

    def build_right_walls(self, row_idx: int, row_sets: List[int]) -> Grid:
        """
        Строит или убирает правые стены между ячейками текущей строки.

        Args:
            row_idx: Индекс текущей логической строки лабиринта.
            row_sets: Список идентификаторов множеств для ячеек строки.

        Returns:
            Текущее состояние матрицы лабиринта.
        """
        gr = 2 * row_idx + 1
        for c in range(self.width - 1):
            same_set = row_sets[c] == row_sets[c + 1]
            if not same_set and self._rng.choice([True, False]):
                self.list_maze[gr][2 * c + 2] = PATH
                old_set = row_sets[c + 1]
                new_set = row_sets[c]
                for idx in range(self.width):
                    if row_sets[idx] == old_set:
                        row_sets[idx] = new_set
        return [r[:] for r in self.list_maze]

    def build_bottom_walls(
        self, row_idx: int, row_sets: List[int], next_set_id: List[int]
    ) -> Grid:
        """
        Создает проходы вниз для каждого множества текущей строки.

        Args:
            row_idx: Индекс текущей логической строки лабиринта.
            row_sets: Список идентификаторов множеств текущей строки.
            next_set_id: Счетчик следующего свободного идентификатора.

        Returns:
            Текущее состояние матрицы лабиринта.
        """
        if row_idx >= self.height - 1:
            return [r[:] for r in self.list_maze]

        gr = 2 * row_idx + 1
        sets_members: Dict[int, List[int]] = {}
        for c, s_id in enumerate(row_sets):
            sets_members.setdefault(s_id, []).append(c)

        next_row_sets = [0 for _ in range(self.width)]
        for s_id, members in sets_members.items():
            num_down = self._rng.randint(1, len(members))
            for c in self._rng.sample(members, num_down):
                self.list_maze[gr + 1][2 * c + 1] = PATH
                next_row_sets[c] = s_id

        current_next_id = next(iter(next_set_id))
        for c in range(self.width):
            if next_row_sets[c] == 0:
                next_row_sets[c] = current_next_id
                current_next_id += 1
        next_set_id[:] = [current_next_id]

        row_sets[:] = next_row_sets
        return [r[:] for r in self.list_maze]

    def check_walls(self, row_idx: int, row_sets: List[int]) -> Grid:
        """
        Обрабатывает последнюю строку лабиринта.

        Объединяет все соседние ячейки из разных множеств, убирая стены.

        Args:
            row_idx: Индекс текущей логической строки лабиринта.
            row_sets: Список идентификаторов множеств текущей строки.

        Returns:
            Текущее состояние матрицы лабиринта.
        """
        if row_idx == self.height - 1:
            gr = 2 * row_idx + 1
            for c in range(self.width - 1):
                if row_sets[c] != row_sets[c + 1]:
                    self.list_maze[gr][2 * c + 2] = PATH
                    old_set = row_sets[c + 1]
                    new_set = row_sets[c]
                    for idx in range(self.width):
                        if row_sets[idx] == old_set:
                            row_sets[idx] = new_set
        return [r[:] for r in self.list_maze]

    def _generate_eller(self) -> None:
        """Выполняет полный цикл генерации лабиринта по алгоритму Эллера."""
        total_rows = 2 * self.height + 1
        self.list_maze = [self.init_base_data(r) for r in range(total_rows)]
        self.generation_frames.append([r[:] for r in self.list_maze])

        row_sets = list(range(1, self.width + 1))
        next_set_id = [self.width + 1]

        for r in range(self.height):
            self.list_maze = self.build_right_walls(r, row_sets)
            self.generation_frames.append([row[:] for row in self.list_maze])

            self.list_maze = self.build_bottom_walls(r, row_sets, next_set_id)
            self.generation_frames.append([row[:] for row in self.list_maze])

            self.list_maze = self.check_walls(r, row_sets)
            self.generation_frames.append([row[:] for row in self.list_maze])

    def _is_walkable(self, r: int, c: int) -> bool:
        """Проверяет, что клетка в границах и является проходом ('1')."""
        if not self.list_maze:
            return False
        cols = len(next(iter(self.list_maze)))
        return (
            0 <= r < len(self.list_maze)
            and 0 <= c < cols
            and self.list_maze[r][c] == PATH
        )

    def _jump(
        self, r: int, c: int, dr: int, dc: int, goal: Point
    ) -> Optional[Point]:
        """Выполняет ортогональный прыжок для Jump Point Search."""
        nr, nc = r + dr, c + dc
        if not self._is_walkable(nr, nc):
            return None

        if (nr, nc) == goal:
            return (nr, nc)

        if dr == 0:
            if self._is_walkable(nr - 1, nc) or self._is_walkable(nr + 1, nc):
                return (nr, nc)
        elif dc == 0:
            if self._is_walkable(nr, nc - 1) or self._is_walkable(nr, nc + 1):
                return (nr, nc)

        return self._jump(nr, nc, dr, dc, goal)

    @staticmethod
    def _reconstruct_full_path(jump_points: List[Point]) -> List[List[int]]:
        """Восстанавливает пошаговый путь [[r, c], ...] по точкам прыжков."""
        if not jump_points:
            return []

        start_r, start_c = next(iter(jump_points))
        full_path: List[List[int]] = [[start_r, start_c]]
        for i in range(len(jump_points) - 1):
            r1, c1 = jump_points[i]
            r2, c2 = jump_points[i + 1]
            dr = 0 if r1 == r2 else (1 if r2 > r1 else -1)
            dc = 0 if c1 == c2 else (1 if c2 > c1 else -1)

            curr_r, curr_c = r1, c1
            while (curr_r, curr_c) != (r2, c2):
                curr_r += dr
                curr_c += dc
                full_path.append([curr_r, curr_c])

        return full_path

    @staticmethod
    def _heuristic(a: Point, b: Point) -> int:
        """Вычисляет манхэттенское расстояние между двумя точками."""
        r1, c1 = a
        r2, c2 = b
        return abs(r1 - r2) + abs(c1 - c2)

    @classmethod
    def _trace_path(
        cls, came_from: Dict[Point, Point], current: Point
    ) -> List[List[int]]:
        """Собирает полный путь от старта до текущей точки."""
        jumps = [current]
        trace = current
        while trace in came_from:
            trace = came_from[trace]
            jumps.append(trace)
        jumps.reverse()
        return cls._reconstruct_full_path(jumps)

    @staticmethod
    def _is_reverse_dir(
        current: Point, parent: Optional[Point], direction: Tuple[int, int]
    ) -> bool:
        """Проверяет, направлено ли движение строго назад к родителю."""
        if parent is None:
            return False
        cur_r, cur_c = current
        pr, pc = parent
        p_dr = 0 if cur_r == pr else (1 if cur_r > pr else -1)
        p_dc = 0 if cur_c == pc else (1 if cur_c > pc else -1)
        return direction == (-p_dr, -p_dc)

    def _expand_neighbors(
        self, current: Point, current_g: int, state: _SearchState
    ) -> None:
        """Ищет точки прыжков по четырем направлениям и обновляет очередь."""
        cur_r, cur_c = current
        parent = state.came_from.get(current)
        for direction in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            if self._is_reverse_dir(current, parent, direction):
                continue

            dr, dc = direction
            jp = self._jump(cur_r, cur_c, dr, dc, state.end_pt)
            if jp is not None and jp not in state.closed_set:
                tentative_g = current_g + self._heuristic(current, jp)
                if tentative_g < state.g_score.get(jp, float("inf")):
                    state.came_from[jp] = current
                    state.g_score[jp] = tentative_g
                    f_score = tentative_g + self._heuristic(jp, state.end_pt)
                    heapq.heappush(state.open_set, (f_score, tentative_g, jp))

    def solve_maze_steps(
        self,
        start: Optional[Point] = None,
        end: Optional[Point] = None,
    ) -> Generator[Tuple[Set[Point], List[List[int]]], None, None]:
        """
        Пошагово решает лабиринт алгоритмом Jump Point Search (JPS).

        Args:
            start: Начальная точка (row, col). По умолчанию (1, 1).
            end: Конечная точка (row, col). По умолчанию (rows - 2, cols - 2).

        Yields:
            Кортеж (посещенные_узлы, текущий_путь) для визуализации.
        """
        rows = len(self.list_maze)
        cols = len(next(iter(self.list_maze)))
        start_pt: Point = start if start is not None else (1, 1)
        end_pt: Point = end if end is not None else (rows - 2, cols - 2)

        self.list_way = []
        if not self._is_walkable(*start_pt) or not self._is_walkable(*end_pt):
            return

        state = _SearchState(
            end_pt=end_pt,
            open_set=[(self._heuristic(start_pt, end_pt), 0, start_pt)],
            g_score={start_pt: 0},
        )

        while state.open_set:
            _, current_g, current = heapq.heappop(state.open_set)
            if current in state.closed_set:
                continue
            state.closed_set.add(current)

            current_path = self._trace_path(state.came_from, current)
            yield set(state.closed_set), current_path

            if current == end_pt:
                self.list_way = current_path
                return

            self._expand_neighbors(current, current_g, state)

    def solve_maze(
        self,
        start: Optional[Point] = None,
        end: Optional[Point] = None,
    ) -> List[List[int]]:
        """
        Решает лабиринт алгоритмом JPS и сохраняет путь в self.list_way.

        Args:
            start: Начальная точка (row, col). По умолчанию (1, 1).
            end: Конечная точка (row, col). По умолчанию (rows - 2, cols - 2).

        Returns:
            Список координат пути [[row, col], ...].
        """
        for _ in self.solve_maze_steps(start=start, end=end):
            pass
        return self.list_way


def generate_maze(height: int, width: int, seed: Optional[int] = None) -> Grid:
    """
    Генерирует матрицу лабиринта заданных размеров по алгоритму Эллера.

    Args:
        height: Высота лабиринта в ячейках.
        width: Ширина лабиринта в ячейках.
        seed: Начальное значение генератора случайных чисел.

    Returns:
        Двумерный список строк ('0' — стена, '1' — проход).
    """
    return Maze(height=height, width=width, seed=seed).list_maze


def solve_maze(
    grid: Grid, start: Optional[Point] = None, end: Optional[Point] = None
) -> List[List[int]]:
    """
    Находит кратчайший путь в переданной матрице лабиринта алгоритмом JPS.

    Args:
        grid: Двумерный список строк ('0' — стена, '1' — проход).
        start: Начальная точка (row, col).
        end: Конечная точка (row, col).

    Returns:
        Список координат пути [[row, col], ...].
    """
    maze = Maze(height=1, width=1, grid=grid)
    return maze.solve_maze(start=start, end=end)
