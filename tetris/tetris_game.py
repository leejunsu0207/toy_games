from enum import Enum
import pygame
from constants import LOCK_DELAY, LOCK_MAX_RESETS
from base_game import BaseGame
from tetris.board import Board
from tetris.score import ScoreManager
from tetris.renderer import Renderer
from tetris.tetromino import Tetromino, WALL_KICKS


class GameState(Enum):
    PLAYING = 'playing'
    PAUSED = 'paused'
    GAME_OVER = 'game_over'


class TetrisGame(BaseGame):
    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.board = Board()
        self.score_manager = ScoreManager()
        self.renderer = Renderer(self.screen)

        self.current_piece: Tetromino = Tetromino.random_piece()
        self.next_piece: Tetromino = Tetromino.random_piece()
        self.state = GameState.PLAYING

        self.fall_timer = pygame.time.get_ticks()
        self.lock_timer = 0
        self.is_on_ground = False
        self.lock_reset_count = 0

    def on_enter(self):
        self._restart()
        pygame.key.set_repeat(170, 50)

    def on_exit(self):
        pygame.key.set_repeat(0, 0)

    def handle_event(self, event: pygame.event.Event) -> str | None:
        if event.type != pygame.KEYDOWN:
            return None

        if self.state == GameState.GAME_OVER:
            if event.key == pygame.K_r:
                self._restart()
            elif event.key == pygame.K_ESCAPE:
                return 'back'
            return None

        if event.key == pygame.K_ESCAPE:
            return 'back'

        if event.key == pygame.K_p:
            if self.state == GameState.PLAYING:
                self.state = GameState.PAUSED
            elif self.state == GameState.PAUSED:
                self.state = GameState.PLAYING
                self.fall_timer = pygame.time.get_ticks()
            return None

        if self.state == GameState.PAUSED:
            return None

        if event.key == pygame.K_LEFT:
            if self._try_move(-1, 0) and self.is_on_ground and self.lock_reset_count < LOCK_MAX_RESETS:
                self.lock_timer = pygame.time.get_ticks()
                self.lock_reset_count += 1
        elif event.key == pygame.K_RIGHT:
            if self._try_move(1, 0) and self.is_on_ground and self.lock_reset_count < LOCK_MAX_RESETS:
                self.lock_timer = pygame.time.get_ticks()
                self.lock_reset_count += 1
        elif event.key == pygame.K_DOWN:
            if self._try_move(0, 1):
                self.score_manager.add_soft_drop()
                self.fall_timer = pygame.time.get_ticks()
        elif event.key in (pygame.K_UP, pygame.K_x):
            self._try_rotate(1)
        elif event.key == pygame.K_z:
            self._try_rotate(-1)
        elif event.key == pygame.K_SPACE:
            self._hard_drop()
        elif event.key == pygame.K_r:
            self._restart()
        return None

    def update(self) -> str | None:
        self._update()
        return None

    def draw(self, screen: pygame.Surface) -> None:
        ghost = (self.board.get_ghost_position(self.current_piece)
                 if self.state == GameState.PLAYING else None)
        self.renderer.render(
            self.board,
            self.current_piece if self.state != GameState.GAME_OVER else None,
            ghost,
            self.score_manager,
            self.next_piece,
            self.state.value,
        )

    def _spawn_piece(self):
        self.current_piece = self.next_piece
        self.next_piece = Tetromino.random_piece()
        self.is_on_ground = False
        self.lock_reset_count = 0
        if not self.board.is_valid_position(self.current_piece.get_cells()):
            self.state = GameState.GAME_OVER

    def _try_move(self, dx: int, dy: int) -> bool:
        cells = [(x + dx, y + dy) for x, y in self.current_piece.get_cells()]
        if self.board.is_valid_position(cells):
            self.current_piece.move(dx, dy)
            return True
        return False

    def _try_rotate(self, direction: int) -> bool:
        old_rot = self.current_piece.rotation
        self.current_piece.rotate(direction)
        new_rot = self.current_piece.rotation

        kick_table = WALL_KICKS['I' if self.current_piece.shape_type == 'I' else 'standard']
        kicks = kick_table.get((old_rot, new_rot), [(0, 0)])

        for kx, ky in kicks:
            cells = [(x + kx, y + ky) for x, y in self.current_piece.get_cells()]
            if self.board.is_valid_position(cells):
                self.current_piece.move(kx, ky)
                if self.is_on_ground and self.lock_reset_count < LOCK_MAX_RESETS:
                    self.lock_timer = pygame.time.get_ticks()
                    self.lock_reset_count += 1
                return True

        self.current_piece.rotation = old_rot
        return False

    def _hard_drop(self):
        cells_dropped = 0
        while True:
            next_cells = [(x, y + 1) for x, y in self.current_piece.get_cells()]
            if not self.board.is_valid_position(next_cells):
                break
            self.current_piece.y += 1
            cells_dropped += 1
        self.score_manager.add_hard_drop(cells_dropped)
        self._lock_piece()

    def _lock_piece(self):
        self.board.lock_piece(self.current_piece)
        cleared = self.board.clear_lines()
        if cleared:
            self.score_manager.add_lines(cleared)
        self._spawn_piece()
        self.fall_timer = pygame.time.get_ticks()
        self.is_on_ground = False

    def _update(self):
        if self.state != GameState.PLAYING:
            return

        now = pygame.time.get_ticks()
        fall_speed = self.score_manager.get_fall_speed()

        if now - self.fall_timer >= fall_speed:
            if self._try_move(0, 1):
                self.fall_timer = now
                self.is_on_ground = False
            else:
                if not self.is_on_ground:
                    self.is_on_ground = True
                    self.lock_timer = now
                    self.lock_reset_count = 0

        if self.is_on_ground and now - self.lock_timer >= LOCK_DELAY:
            self._lock_piece()

    def _restart(self):
        self.board.reset()
        self.score_manager.reset()
        self.current_piece = Tetromino.random_piece()
        self.next_piece = Tetromino.random_piece()
        self.state = GameState.PLAYING
        self.fall_timer = pygame.time.get_ticks()
        self.is_on_ground = False
        self.lock_reset_count = 0
