import pygame
from base_game import BaseGame
from constants import FPS
from mario.mario_constants import (
    MARIO_SCREEN_W, MARIO_SCREEN_H, HUD_HEIGHT, LEVEL_TIME_LIMIT,
    GRAVITY, MAX_FALL_SPEED, MOVE_SPEED, SCROLL_MARGIN,
    TILE_SIZE, FLAG_SLIDE_SPEED,
)
from mario.entities import Mario, Platform, Pipe, Goomba, Coin, Flag, QuestionBlock, Mushroom
from mario.physics import resolve_platform_collision, check_mario_enemy, update_goomba
from mario.level_data import parse_level, LEVELS
from mario.mario_renderer import MarioRenderer


class MarioGame(BaseGame):
    def __init__(self, screen: pygame.Surface):
        import mario.sprites as sprites
        sprites.export_all()   # 내장 스프라이트를 mario/assets/에 PNG로 내보내기 (파일 없을 때만)
        self.screen = screen
        self.renderer = MarioRenderer(screen)
        self._load_level(1)

    # ── 레벨 로드 ────────────────────────────────────────────────────────────

    def _load_level(self, level_num: int):
        self.level_num = level_num
        mario, all_platforms, pipes, goombas, coins, flag, question_blocks, meta = parse_level(
            level_num, TILE_SIZE, HUD_HEIGHT
        )
        self.mario: Mario = mario
        self.pipes: list[Pipe] = pipes
        self.flag: Flag | None = flag
        self.question_blocks: list[QuestionBlock] = question_blocks
        self.mushrooms: list[Mushroom] = []

        # 레이어 분리
        self._surface_platforms = [p for p in all_platforms if p.layer == 0]
        self._underground_platforms = [p for p in all_platforms if p.layer == 1]
        self._surface_goombas = goombas
        self._surface_coins = [c for c in coins if True]  # 지상 코인만 (지하 코인은 X로 내려감)
        self._underground_coins = []

        # 지하 코인: layer 기준이 없으니 Y 좌표로 분리
        underground_y_start = HUD_HEIGHT + 10 * TILE_SIZE
        self._surface_coins   = [c for c in coins if c.rect.y < underground_y_start]
        self._underground_coins = [c for c in coins if c.rect.y >= underground_y_start]

        # 텍스트
        self._world_texts = meta.get('texts', [])

        # 워프 메타
        self._warp_entry = meta['warp_entry']         # (wx, wy) 'a' 위치
        self._warp_exit_pos = meta['warp_exit']        # (wx, wy) 'b' 위치
        self._underground_camera_y = meta['underground_camera_y']

        # 워프 파이프 캡 플랫폼 모음
        self._warp_entry_platforms = [p for p in self._surface_platforms if p.is_warp_entry]

        # 지상 복귀 위치: PA 파이프 바로 오른쪽 (파이프 위)
        if self._warp_entry_platforms:
            cap = self._warp_entry_platforms[0]
            self._warp_surface_return = (cap.rect.x + TILE_SIZE * 2 + 4,
                                          cap.rect.y - mario.rect.height)
        else:
            self._warp_surface_return = (mario.rect.x, mario.rect.y)

        # 초기 상태: 지상
        self.underground = False
        self.camera_y = 0
        self.platforms: list[Platform] = self._surface_platforms
        self.goombas: list[Goomba] = self._surface_goombas
        self.coins: list[Coin] = self._surface_coins

        level_rows = 10
        self.ground_y = HUD_HEIGHT + (level_rows - 1) * TILE_SIZE

        self.scroll_x = 0
        self.timer_frames = LEVEL_TIME_LIMIT * FPS
        self.state = 'playing'
        self.death_timer = 0
        self.flag_drop_y = 0
        self.clear_timer = 0
        self._warp_cooldown = 0  # 워프 후 재진입 방지 쿨다운

    # ── BaseGame 인터페이스 ──────────────────────────────────────────────────

    def on_enter(self):
        self._load_level(1)

    def on_exit(self):
        pass

    _JUMP_KEYS = (pygame.K_UP, pygame.K_SPACE, pygame.K_z)

    def handle_event(self, event: pygame.event.Event) -> str | None:
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            return 'back'

        if self.state in ('gameover', 'clear'):
            if event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                next_level = self.level_num + 1 if self.state == 'clear' else 1
                if next_level not in LEVELS:
                    next_level = 1
                prev_score = self.mario.score if self.state == 'clear' else 0
                self._load_level(next_level)
                self.mario.score = prev_score
            return None

        if self.state in ('dead', 'flag_slide'):
            return None

        if event.type == pygame.KEYDOWN:
            if event.key in self._JUMP_KEYS:
                self.mario.request_jump()

        elif event.type == pygame.KEYUP:
            if event.key in self._JUMP_KEYS:
                self.mario.cut_jump()

        return None

    def update(self) -> str | None:
        if self.state == 'dead':
            self._update_dead()
        elif self.state == 'flag_slide':
            self._update_flag_slide()
        elif self.state == 'playing':
            self._update_playing()
        return None

    def draw(self, screen: pygame.Surface) -> None:
        self.renderer.render(
            self.mario, self.platforms, self.pipes,
            self.goombas, self.coins, self.flag,
            self.scroll_x, self.state, self.timer_frames,
            self.level_num, self.flag_drop_y,
            self.question_blocks, self.mushrooms,
            camera_y=self.camera_y,
            underground=self.underground,
            warp_exit_pos=self._warp_exit_pos if self.underground else None,
            world_texts=self._world_texts,
        )

    # ── 게임플레이 업데이트 ───────────────────────────────────────────────────

    def _enter_underground(self):
        if not self._warp_entry:
            return
        self.underground = True
        self.camera_y = self._underground_camera_y
        self.platforms = self._underground_platforms
        self.goombas = []
        self.coins = self._underground_coins
        wx, wy = self._warp_entry
        self.mario.rect.x = wx
        self.mario.rect.bottom = wy + TILE_SIZE
        self.mario.vel_x = 0.0
        self.mario.vel_y = 0.0
        self.scroll_x = max(0, wx - MARIO_SCREEN_W // 2)
        self._warp_cooldown = 60

    def _exit_underground(self):
        self.underground = False
        self.camera_y = 0
        self.platforms = self._surface_platforms
        self.goombas = self._surface_goombas
        self.coins = self._surface_coins
        rx, ry = self._warp_surface_return
        self.mario.rect.x = rx
        self.mario.rect.y = ry
        self.mario.vel_x = 0.0
        self.mario.vel_y = 0.0
        self.scroll_x = max(0, rx - MARIO_SCREEN_W // 2)
        self._warp_cooldown = 60

    def _update_playing(self):
        keys = pygame.key.get_pressed()

        if self._warp_cooldown > 0:
            self._warp_cooldown -= 1

        self.mario.vel_x = 0.0
        if keys[pygame.K_LEFT]:
            self.mario.vel_x = -MOVE_SPEED
            self.mario.facing_right = False
        if keys[pygame.K_RIGHT]:
            self.mario.vel_x = MOVE_SPEED
            self.mario.facing_right = True

        self.mario.apply_gravity()
        self.mario.tick_walk_anim()
        ceiling_hits = resolve_platform_collision(self.mario, self.platforms, HUD_HEIGHT)

        self.mario.process_jump()

        if self.mario.rect.top < HUD_HEIGHT:
            self.mario.rect.top = HUD_HEIGHT
            self.mario.vel_y = 0

        if self.mario.rect.left < self.scroll_x:
            self.mario.rect.left = self.scroll_x

        if self.mario.rect.centerx - self.scroll_x > SCROLL_MARGIN:
            self.scroll_x = self.mario.rect.centerx - SCROLL_MARGIN

        # ? 블록 트리거 + 깨지는 벽돌 처리
        for plat in ceiling_hits:
            if hasattr(plat, 'source') and plat.source is not None:
                qb = plat.source
                if not qb.used and not qb.mushroom_out:
                    qb.used = True
                    qb.mushroom_out = True
                    qb.bump_offset = -6
                    qb.bump_timer = 10
                    mx = qb.rect.x + (TILE_SIZE - Mushroom.WIDTH) // 2
                    my = qb.rect.y - Mushroom.HEIGHT
                    self.mushrooms.append(Mushroom(mx, my))
            elif getattr(plat, 'breakable', False) and not plat.broken:
                if self.mario.size == 'big':
                    plat.broken = True

        # ? 블록 bump 애니메이션
        for qb in self.question_blocks:
            if qb.bump_timer > 0:
                qb.bump_timer -= 1
                if qb.bump_timer <= 5:
                    qb.bump_offset += 2   # 내려오기
                if qb.bump_timer <= 0:
                    qb.bump_offset = 0

        # 버섯 업데이트
        for mush in self.mushrooms:
            if mush.collected or not mush.alive:
                continue
            if mush.emerging:
                mush.emerge_timer -= 1
                mush.rect.y -= 1
                if mush.emerge_timer <= 0:
                    mush.emerging = False
                continue

            # 중력
            mush.vel_y = min(mush.vel_y + GRAVITY, MAX_FALL_SPEED)

            # 수평 이동 + 벽 충돌
            mush.rect.x += round(mush.vel_x)
            for plat in self.platforms:
                if mush.rect.colliderect(plat.rect):
                    if mush.vel_x > 0:
                        mush.rect.right = plat.rect.left
                    else:
                        mush.rect.left = plat.rect.right
                    mush.vel_x *= -1
                    break

            # 수직 이동 + 착지
            mush.rect.y += round(mush.vel_y)
            for plat in self.platforms:
                if mush.rect.colliderect(plat.rect):
                    if mush.vel_y >= 0:
                        mush.rect.bottom = plat.rect.top
                    else:
                        mush.rect.top = plat.rect.bottom
                    mush.vel_y = 0
                    break

            # 낙사
            if mush.rect.top > MARIO_SCREEN_H + 80:
                mush.alive = False
                continue

            # 마리오 수집
            if self.mario.rect.colliderect(mush.rect):
                mush.collected = True
                self.mario.grow()
                self.mario.score += 1000

        # 굼바 업데이트
        for goomba in self.goombas:
            if not goomba.alive and not goomba.squished:
                continue
            update_goomba(goomba, self.platforms)
            if not goomba.squished:
                result = check_mario_enemy(self.mario, goomba)
                if result == 'stomp':
                    goomba.squished = True
                    goomba.squish_timer = FPS // 2
                    self.mario.vel_y = -7
                    self.mario.score += 200
                elif result == 'damage':
                    if self.mario.invincible <= 0:
                        if self.mario.size == 'big':
                            self.mario.shrink()
                        else:
                            self._kill_mario()
                            return

        # squish 만료
        for goomba in self.goombas:
            if goomba.squished and goomba.squish_timer <= 0:
                goomba.alive = False
                goomba.squished = False

        # 코인 애니메이션 + 수집
        for coin in self.coins:
            if not coin.collected:
                coin.tick_anim()
                if self.mario.rect.colliderect(coin.rect):
                    coin.collected = True
                    self.mario.score += 100

        # 워프 파이프 진입 (지상 → 지하)
        if (not self.underground and self._warp_cooldown == 0
                and self.mario.on_ground and keys[pygame.K_DOWN]):
            probe = pygame.Rect(
                self.mario.rect.x + 2, self.mario.rect.bottom,
                self.mario.rect.width - 4, 4
            )
            for wp in self._warp_entry_platforms:
                if probe.colliderect(wp.rect):
                    self._enter_underground()
                    return

        # 지하 출구: 수평 파이프 입구에 닿으면 자동 워프
        if self.underground and self._warp_cooldown == 0 and self._warp_exit_pos:
            wx, wy = self._warp_exit_pos
            pipe_left_x = wx - 2 * TILE_SIZE   # 파이프 왼쪽 입구 x
            pipe_top_y  = wy - TILE_SIZE        # 파이프 위쪽 y
            pipe_bot_y  = wy + TILE_SIZE        # 파이프 아래쪽 y
            if (self.mario.rect.right >= pipe_left_x
                    and self.mario.rect.bottom > pipe_top_y
                    and self.mario.rect.top < pipe_bot_y):
                self._exit_underground()
                return

        # 깃발 터치
        if not self.underground and self.flag and not self.flag.reached:
            if self.mario.rect.colliderect(self.flag.pole_rect):
                self._start_flag_slide()
                return

        # 낙사
        if self.mario.rect.top > MARIO_SCREEN_H + 80 + self.camera_y:
            self._kill_mario()
            return

        # 타이머
        self.timer_frames -= 1
        if self.timer_frames <= 0:
            self._kill_mario()

        # 무적 / 성장 애니메이션 카운트다운
        if self.mario.invincible > 0:
            self.mario.invincible -= 1
        if self.mario.grow_anim > 0:
            self.mario.grow_anim -= 1

    # ── 깃발 슬라이드 ─────────────────────────────────────────────────────────

    def _start_flag_slide(self):
        self.flag.reached = True
        self.state = 'flag_slide'
        self.mario.vel_x = 0
        self.mario.vel_y = 0
        self.mario.facing_right = True
        self.mario.rect.centerx = self.flag.pole_rect.centerx
        self.mario.score += max(0, self.timer_frames // FPS) * 10

    def _update_flag_slide(self):
        self.mario.rect.y += FLAG_SLIDE_SPEED

        max_drop = self.flag.POLE_H - self.flag.FLAG_H - 10
        if self.flag_drop_y < max_drop:
            self.flag_drop_y += FLAG_SLIDE_SPEED

        if self.mario.rect.bottom >= self.ground_y:
            self.mario.rect.bottom = self.ground_y
            self.state = 'clear'

    # ── 사망 / 리스폰 ────────────────────────────────────────────────────────

    def _kill_mario(self):
        self.mario.lives -= 1
        if self.mario.lives <= 0:
            self.state = 'gameover'
        else:
            self.state = 'dead'
            self.death_timer = FPS * 2

    def _update_dead(self):
        self.death_timer -= 1
        if self.death_timer <= 0:
            prev_lives = self.mario.lives
            prev_score = self.mario.score
            self._load_level(self.level_num)
            self.mario.lives = prev_lives
            self.mario.score = prev_score
