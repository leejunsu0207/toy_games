import pygame
from constants import (
    BOARD_WIDTH, BOARD_HEIGHT, CELL_SIZE, SIDEBAR_WIDTH, SCREEN_WIDTH, SCREEN_HEIGHT,
    COLORS, GHOST_COLOR, GRID_COLOR, BG_COLOR, SIDEBAR_BG, TEXT_COLOR,
)
from tetris.board import Board
from tetris.score import ScoreManager
from tetris.tetromino import Tetromino, SHAPES


class Renderer:
    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.font_large = pygame.font.SysFont('consolas', 28, bold=True)
        self.font_small = pygame.font.SysFont('consolas', 20)
        self.board_surface = pygame.Surface((BOARD_WIDTH * CELL_SIZE, BOARD_HEIGHT * CELL_SIZE))
        self.sidebar_x = BOARD_WIDTH * CELL_SIZE

    def _draw_cell(self, surface: pygame.Surface, col: int, row: int, color: tuple, alpha: int = 255):
        rect = pygame.Rect(col * CELL_SIZE, row * CELL_SIZE, CELL_SIZE - 1, CELL_SIZE - 1)
        if alpha < 255:
            cell_surf = pygame.Surface((CELL_SIZE - 1, CELL_SIZE - 1), pygame.SRCALPHA)
            cell_surf.fill((*color, alpha))
            surface.blit(cell_surf, rect.topleft)
        else:
            pygame.draw.rect(surface, color, rect)

    def _draw_board(self, board: Board):
        self.board_surface.fill(BG_COLOR)
        for c in range(BOARD_WIDTH + 1):
            pygame.draw.line(self.board_surface, GRID_COLOR,
                             (c * CELL_SIZE, 0), (c * CELL_SIZE, BOARD_HEIGHT * CELL_SIZE))
        for r in range(BOARD_HEIGHT + 1):
            pygame.draw.line(self.board_surface, GRID_COLOR,
                             (0, r * CELL_SIZE), (BOARD_WIDTH * CELL_SIZE, r * CELL_SIZE))
        for r in range(BOARD_HEIGHT):
            for c in range(BOARD_WIDTH):
                cid = board.grid[r][c]
                if cid:
                    self._draw_cell(self.board_surface, c, r, COLORS[cid])

    def _draw_piece(self, cells: list[tuple[int, int]], color: tuple, alpha: int = 255):
        for x, y in cells:
            if y >= 0:
                self._draw_cell(self.board_surface, x, y, color, alpha)

    def _draw_sidebar(self, score_manager: ScoreManager, next_piece: Tetromino):
        sidebar = pygame.Surface((SIDEBAR_WIDTH, SCREEN_HEIGHT))
        sidebar.fill(SIDEBAR_BG)

        label = self.font_small.render('NEXT', True, TEXT_COLOR)
        sidebar.blit(label, (20, 20))

        preview_offsets = SHAPES[next_piece.shape_type][0]
        min_col = min(c for c, _ in preview_offsets)
        min_row = min(r for _, r in preview_offsets)
        for c, r in preview_offsets:
            rect = pygame.Rect(
                20 + (c - min_col) * (CELL_SIZE - 5),
                55 + (r - min_row) * (CELL_SIZE - 5),
                CELL_SIZE - 6, CELL_SIZE - 6,
            )
            pygame.draw.rect(sidebar, COLORS[next_piece.color_id], rect)

        y_offset = 180
        for label_text, value in [
            ('SCORE', str(score_manager.score)),
            ('LEVEL', str(score_manager.level)),
            ('LINES', str(score_manager.total_lines)),
        ]:
            lbl = self.font_small.render(label_text, True, TEXT_COLOR)
            val = self.font_large.render(value, True, (255, 255, 255))
            sidebar.blit(lbl, (20, y_offset))
            sidebar.blit(val, (20, y_offset + 24))
            y_offset += 80

        y_offset += 20
        for line in ['←→ : 이동', '↑/Z : 회전', '↓ : 소프트드롭', 'SPC: 하드드롭', 'P : 일시정지', 'R : 재시작']:
            hint = pygame.font.SysFont('malgun gothic', 14).render(line, True, (120, 120, 120))
            sidebar.blit(hint, (10, y_offset))
            y_offset += 20

        self.screen.blit(sidebar, (self.sidebar_x, 0))

    def _draw_overlay(self, text_lines: list[str]):
        overlay = pygame.Surface((BOARD_WIDTH * CELL_SIZE, BOARD_HEIGHT * CELL_SIZE), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        self.screen.blit(overlay, (0, 0))
        center_x = (BOARD_WIDTH * CELL_SIZE) // 2
        y = BOARD_HEIGHT * CELL_SIZE // 2 - len(text_lines) * 20
        for line in text_lines:
            surf = self.font_large.render(line, True, (255, 255, 255))
            self.screen.blit(surf, (center_x - surf.get_width() // 2, y))
            y += 44

    def render(self, board: Board, active_piece: Tetromino | None,
               ghost_cells: list[tuple[int, int]] | None,
               score_manager: ScoreManager, next_piece: Tetromino,
               state: str):
        self._draw_board(board)

        if ghost_cells:
            self._draw_piece(ghost_cells, GHOST_COLOR, 180)

        if active_piece:
            self._draw_piece(active_piece.get_cells(), COLORS[active_piece.color_id])

        self.screen.blit(self.board_surface, (0, 0))
        self._draw_sidebar(score_manager, next_piece)

        if state == 'game_over':
            self._draw_overlay(['GAME OVER', 'R : 재시작', 'ESC : 종료'])
        elif state == 'paused':
            self._draw_overlay(['PAUSED', 'P : 계속하기'])

        pygame.display.flip()
