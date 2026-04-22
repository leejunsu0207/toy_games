from constants import BOARD_WIDTH, BOARD_HEIGHT
from tetris.tetromino import Tetromino


class Board:
    def __init__(self):
        self.width = BOARD_WIDTH
        self.height = BOARD_HEIGHT
        self.grid: list[list[int]] = [[0] * self.width for _ in range(self.height)]

    def is_valid_position(self, cells: list[tuple[int, int]]) -> bool:
        for x, y in cells:
            if x < 0 or x >= self.width:
                return False
            if y >= self.height:
                return False
            if y >= 0 and self.grid[y][x] != 0:
                return False
        return True

    def lock_piece(self, tetromino: Tetromino):
        for x, y in tetromino.get_cells():
            if 0 <= y < self.height and 0 <= x < self.width:
                self.grid[y][x] = tetromino.color_id

    def clear_lines(self) -> int:
        full_rows = [r for r in range(self.height) if all(self.grid[r])]
        for r in full_rows:
            del self.grid[r]
            self.grid.insert(0, [0] * self.width)
        return len(full_rows)

    def is_game_over(self) -> bool:
        return any(self.grid[0])

    def get_ghost_position(self, tetromino: Tetromino) -> list[tuple[int, int]]:
        g = tetromino.clone()
        while True:
            next_cells = [(x, y + 1) for x, y in g.get_cells()]
            if not self.is_valid_position(next_cells):
                break
            g.y += 1
        return g.get_cells()

    def reset(self):
        self.grid = [[0] * self.width for _ in range(self.height)]
