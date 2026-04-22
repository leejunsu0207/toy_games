BOARD_WIDTH = 10
BOARD_HEIGHT = 20
CELL_SIZE = 35

SIDEBAR_WIDTH = 200
SCREEN_WIDTH = BOARD_WIDTH * CELL_SIZE + SIDEBAR_WIDTH
SCREEN_HEIGHT = BOARD_HEIGHT * CELL_SIZE

COLORS = {
    0: (30, 30, 30),
    1: (0, 240, 240),   # I
    2: (0, 0, 240),     # J
    3: (240, 160, 0),   # L
    4: (240, 240, 0),   # O
    5: (0, 240, 0),     # S
    6: (160, 0, 240),   # T
    7: (240, 0, 0),     # Z
}
GHOST_COLOR = (80, 80, 80)
GRID_COLOR = (50, 50, 50)
BG_COLOR = (15, 15, 15)
SIDEBAR_BG = (25, 25, 25)
TEXT_COLOR = (200, 200, 200)

# 레벨별 낙하 간격 (ms), 인덱스 0 미사용
LEVEL_SPEEDS = [
    None,
    800, 720, 640, 550, 470,
    380, 300, 220, 150, 100,
    80,  65,  55,  45,  35,
]

LINE_SCORES = {1: 100, 2: 300, 3: 500, 4: 800}
LINES_PER_LEVEL = 10

LOCK_DELAY = 500        # 착지 후 고정까지 대기 (ms)
LOCK_MAX_RESETS = 15

FPS = 60
