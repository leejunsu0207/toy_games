from constants import LINE_SCORES, LINES_PER_LEVEL, LEVEL_SPEEDS


class ScoreManager:
    def __init__(self):
        self.score = 0
        self.level = 1
        self.total_lines = 0

    def add_lines(self, lines_cleared: int):
        if lines_cleared <= 0:
            return
        base = LINE_SCORES.get(lines_cleared, 0)
        self.score += base * self.level
        self.total_lines += lines_cleared
        self.level = min(self.total_lines // LINES_PER_LEVEL + 1, len(LEVEL_SPEEDS) - 1)

    def add_soft_drop(self, cells: int = 1):
        self.score += cells

    def add_hard_drop(self, cells: int):
        self.score += cells * 2

    def get_fall_speed(self) -> int:
        idx = min(self.level, len(LEVEL_SPEEDS) - 1)
        return LEVEL_SPEEDS[idx]

    def reset(self):
        self.score = 0
        self.level = 1
        self.total_lines = 0
