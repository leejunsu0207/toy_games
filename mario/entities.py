import pygame
from mario.mario_constants import (
    JUMP_VELOCITY, GRAVITY, MAX_FALL_SPEED,
    TILE_SIZE, PIPE_WIDTH, PIPE_CAP_H, PIPE_CAP_EXTRA,
    COYOTE_FRAMES, JUMP_BUFFER_FRAMES, JUMP_CUT_VELOCITY,
    MARIO_SMALL_W, MARIO_SMALL_H, MARIO_BIG_W, MARIO_BIG_H,
    MARIO_INVINCIBLE_FRAMES, MARIO_GROW_ANIM_FRAMES,
)


class Mario:
    WIDTH, HEIGHT = MARIO_SMALL_W, MARIO_SMALL_H

    def __init__(self, x: int, y: int):
        self.rect = pygame.Rect(x, y, self.WIDTH, self.HEIGHT)
        self.vel_x = 0.0
        self.vel_y = 0.0
        self.on_ground = False
        self.alive = True
        self.lives = 3
        self.score = 0
        self.facing_right = True
        self.walk_frame = 0
        self.walk_timer = 0

        self._coyote = 0
        self._jump_buf = 0

        self.size = 'small'          # 'small' | 'big'
        self.invincible = 0          # 무적 프레임 카운터
        self.grow_anim = 0           # 성장 애니메이션 카운터

    # ── 점프 ──────────────────────────────────────────────────────────────────

    def request_jump(self):
        """점프키 눌림 → 버퍼에 기록 (실제 점프는 process_jump에서)."""
        self._jump_buf = JUMP_BUFFER_FRAMES

    def cut_jump(self):
        """점프키 뗌 → 짧게 누른 경우 상승 속도 클램프 (탭 점프 구현)."""
        if self.vel_y < JUMP_CUT_VELOCITY:
            self.vel_y = JUMP_CUT_VELOCITY

    def process_jump(self):
        """
        매 프레임 호출. 버퍼·코요테 타임을 고려해 실제 점프 실행.
        반드시 on_ground 갱신 *이후*에 호출해야 함.
        """
        # 코요테 타임 갱신
        if self.on_ground:
            self._coyote = COYOTE_FRAMES
        elif self._coyote > 0:
            self._coyote -= 1

        # 점프 버퍼 갱신
        if self._jump_buf > 0:
            self._jump_buf -= 1

        # 점프 실행 조건: 버퍼가 남아있고, 지면 위 또는 코요테 유예 중
        if self._jump_buf > 0 and (self.on_ground or self._coyote > 0):
            self.vel_y = JUMP_VELOCITY
            self.on_ground = False
            self._coyote = 0
            self._jump_buf = 0

    # ── 물리 ──────────────────────────────────────────────────────────────────

    def grow(self):
        if self.size == 'small':
            self.size = 'big'
            self.rect.y -= (MARIO_BIG_H - MARIO_SMALL_H)
            self.rect.height = MARIO_BIG_H
            self.grow_anim = MARIO_GROW_ANIM_FRAMES

    def shrink(self):
        if self.size == 'big':
            self.size = 'small'
            self.rect.y += (MARIO_BIG_H - MARIO_SMALL_H)
            self.rect.height = MARIO_SMALL_H
            self.invincible = MARIO_INVINCIBLE_FRAMES

    def apply_gravity(self):
        self.vel_y = min(self.vel_y + GRAVITY, MAX_FALL_SPEED)

    def tick_walk_anim(self):
        if abs(self.vel_x) > 0.1:
            self.walk_timer += 1
            if self.walk_timer >= 8:
                self.walk_timer = 0
                self.walk_frame = 1 - self.walk_frame
        else:
            self.walk_frame = 0
            self.walk_timer = 0


class Platform:
    def __init__(self, x: int, y: int, w: int, h: int, is_ground: bool = False,
                 breakable: bool = False, layer: int = 0, is_wall: bool = False):
        self.rect = pygame.Rect(x, y, w, h)
        self.is_ground = is_ground
        self.breakable = breakable
        self.broken = False
        self.layer = layer      # 0=지상, 1=지하
        self.is_wall = is_wall  # X 타일 (지하 벽)
        self.is_warp_entry = False  # PA 파이프 캡 → True이면 DOWN으로 워프


class Pipe:
    """굴뚝(파이프). 충돌용 rect와 캡 rect를 갖는다."""

    def __init__(self, x: int, y: int, height: int):
        self.x = x
        self.y = y
        self.width = PIPE_WIDTH
        self.height = height
        # 몸통 충돌 rect
        self.rect = pygame.Rect(x, y, self.width, height)
        # 캡(머리 부분) — 몸통보다 PIPE_CAP_EXTRA*2 넓음
        self.cap_rect = pygame.Rect(
            x - PIPE_CAP_EXTRA, y,
            self.width + PIPE_CAP_EXTRA * 2, PIPE_CAP_H
        )

    def to_platforms(self) -> list['Platform']:
        """충돌 처리에 쓸 Platform 목록으로 변환."""
        return [
            Platform(self.rect.x, self.rect.y, self.rect.width, self.rect.height),
            Platform(self.cap_rect.x, self.cap_rect.y, self.cap_rect.width, self.cap_rect.height),
        ]


class Goomba:
    WIDTH, HEIGHT = 28, 26

    def __init__(self, x: int, y: int):
        self.rect = pygame.Rect(x, y, self.WIDTH, self.HEIGHT)
        self.vel_x = -1.5
        self.alive = True
        self.squished = False
        self.squish_timer = 0
        self.walk_frame = 0
        self.walk_timer = 0

    def flip_direction(self):
        self.vel_x *= -1


class Coin:
    WIDTH, HEIGHT = 20, 20
    ANIM_FRAMES = 4
    ANIM_SPEED = 8  # 프레임마다 교체

    def __init__(self, x: int, y: int):
        self.rect = pygame.Rect(
            x + (TILE_SIZE - self.WIDTH) // 2,
            y + (TILE_SIZE - self.HEIGHT) // 2,
            self.WIDTH, self.HEIGHT
        )
        self.collected = False
        self.anim_tick = 0
        self.anim_frame = 0

    def tick_anim(self):
        self.anim_tick += 1
        if self.anim_tick >= self.ANIM_SPEED:
            self.anim_tick = 0
            self.anim_frame = (self.anim_frame + 1) % self.ANIM_FRAMES


class Flag:
    POLE_W = 6
    POLE_H = 192
    FLAG_W = 30
    FLAG_H = 22

    def __init__(self, x: int, ground_top_y: int):
        # 기둥 밑이 ground_top_y에 닿음
        pole_top = ground_top_y - self.POLE_H
        cx = x + TILE_SIZE // 2

        self.pole_rect = pygame.Rect(cx - self.POLE_W // 2, pole_top, self.POLE_W, self.POLE_H)
        self.flag_rect = pygame.Rect(cx, pole_top, self.FLAG_W, self.FLAG_H)
        self.ground_y = ground_top_y
        self.reached = False
        self.flag_drop_y = 0


class QuestionBlock:
    def __init__(self, x: int, y: int, w: int = TILE_SIZE, h: int = TILE_SIZE):
        self.rect = pygame.Rect(x, y, w, h)
        self.used = False
        self.bump_offset = 0    # 머리 박기 애니메이션 (음수 = 위로)
        self.bump_timer = 0
        self.mushroom_out = False  # 이미 버섯 스폰했으면 True


class Mushroom:
    WIDTH, HEIGHT = 28, 28
    EMERGE_FRAMES = 30

    def __init__(self, x: int, y: int):
        self.rect = pygame.Rect(x, y, self.WIDTH, self.HEIGHT)
        self.vel_x = 2.0
        self.vel_y = 0.0
        self.emerging = True
        self.emerge_timer = self.EMERGE_FRAMES
        self.collected = False
        self.alive = True
