import pygame
from mario.mario_constants import (
    MARIO_SCREEN_W, MARIO_SCREEN_H, HUD_HEIGHT, GAME_H, TILE_SIZE,
    PIPE_CAP_H, PIPE_CAP_EXTRA,
    HUD_BG, HUD_TEXT,
)
from mario.entities import Mario, Platform, Pipe, Goomba, Coin, Flag, QuestionBlock, Mushroom
import mario.sprites as sprites

# 구름 위치 (world_x, y, 폭배율)
_CLOUDS = [
    (100, 80, 1.0), (300, 60, 1.3), (520, 90, 0.85),
    (740, 70, 1.1), (950, 85, 1.2), (1140, 65, 0.9),
    (1360, 80, 1.0), (1580, 70, 1.3),
]
# 언덕(덤불) 위치 (world_x)
_HILLS = [60, 340, 640, 940, 1240, 1490]


class MarioRenderer:
    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.font_hud = pygame.font.SysFont('malgun gothic', 16, bold=True)
        self.font_overlay = pygame.font.SysFont('malgun gothic', 38, bold=True)
        self.font_overlay_sm = pygame.font.SysFont('malgun gothic', 23)

    def _sx(self, world_x: int, scroll_x: int) -> int:
        return world_x - scroll_x

    def _sy(self, world_y: int) -> int:
        return world_y - self._camera_y

    # ── 배경 ─────────────────────────────────────────────────────────────────

    def _draw_background(self, scroll_x: int):
        if self._underground:
            # 지하: 검정 배경
            self.screen.fill((0, 0, 0), (0, HUD_HEIGHT, MARIO_SCREEN_W, GAME_H))
            return

        # 지상: 타일 90으로 게임 전체 영역 채우기
        sky_tile = sprites.get('tile_sky')
        tw = sky_tile.get_width()
        th = sky_tile.get_height()
        cols = MARIO_SCREEN_W // tw + 2
        rows = GAME_H // th + 2
        for row in range(rows):
            for col in range(cols):
                self.screen.blit(sky_tile, (col * tw, HUD_HEIGHT + row * th))

        ground_y = HUD_HEIGHT + 9 * TILE_SIZE

        # 언덕(덤불) — 패럴랙스 0.3배
        for hx in _HILLS:
            sx = self._sx(hx, int(scroll_x * 0.3))
            if -160 < sx < MARIO_SCREEN_W + 160:
                self._draw_hill(sx, ground_y)

        # 구름 — 패럴랙스 0.5배
        for cx, cy, scale in _CLOUDS:
            sx = self._sx(cx, int(scroll_x * 0.5))
            if -100 < sx < MARIO_SCREEN_W + 100:
                self._draw_cloud(sx, HUD_HEIGHT + cy)

    def _draw_cloud(self, x: int, y: int):
        """tiles-5 구름 타일 (3×2)."""
        top = [sprites.get('tile_cloud_top_l'), sprites.get('tile_cloud_top_m'), sprites.get('tile_cloud_top_r')]
        bot = [sprites.get('tile_cloud_bot_l'), sprites.get('tile_cloud_bot_m'), sprites.get('tile_cloud_bot_r')]
        tw = TILE_SIZE
        for i, t in enumerate(top):
            self.screen.blit(t, (x + i * tw, y))
        for i, t in enumerate(bot):
            self.screen.blit(t, (x + i * tw, y + tw))

    def _draw_hill(self, sx: int, ground_y: int):
        """tiles-5 언덕 타일 (봉우리 1 + 밑 3)."""
        tw = TILE_SIZE
        base_y = ground_y - tw
        peak_y = base_y - tw
        self.screen.blit(sprites.get('tile_hill_peak'),   (sx + tw, peak_y))
        self.screen.blit(sprites.get('tile_hill_base_l'), (sx,        base_y))
        self.screen.blit(sprites.get('tile_hill_base_m'), (sx + tw,   base_y))
        self.screen.blit(sprites.get('tile_hill_base_r'), (sx + tw*2, base_y))

    # ── 플랫폼 (타일 스프라이트) ──────────────────────────────────────────────

    def _draw_platform(self, plat: Platform, scroll_x: int):
        # QuestionBlock source가 있으면 qblock 렌더러에서 처리
        if getattr(plat, 'source', None) is not None:
            return

        sx = self._sx(plat.rect.x, scroll_x)
        if sx + plat.rect.width < 0 or sx > MARIO_SCREEN_W:
            return

        if getattr(plat, 'broken', False):
            return

        tw = TILE_SIZE
        row_end = (plat.rect.y + tw * 2) if plat.is_ground else (plat.rect.y + plat.rect.height)

        for ty in range(plat.rect.y, row_end, tw):
            sy = self._sy(ty)
            if sy < HUD_HEIGHT or sy > MARIO_SCREEN_H:
                continue
            for col in range(plat.rect.width // tw):
                tx = self._sx(plat.rect.x + col * tw, scroll_x)
                if tx + tw < 0 or tx > MARIO_SCREEN_W:
                    continue
                if getattr(plat, 'is_wall', False):
                    pygame.draw.rect(self.screen, (0, 20, 180),
                                     pygame.Rect(tx, sy, tw, tw))
                elif plat.is_ground:
                    key = 'tile_ug_ground' if getattr(plat, 'layer', 0) == 1 else 'ground'
                    self.screen.blit(sprites.get(key), (tx, sy))
                else:
                    key = 'tile_ug_brick' if getattr(plat, 'layer', 0) == 1 else 'brick'
                    self.screen.blit(sprites.get(key), (tx, sy))

    # ── ? 블록 ───────────────────────────────────────────────────────────────

    def _draw_question_block(self, qb: QuestionBlock, scroll_x: int):
        sx = self._sx(qb.rect.x, scroll_x)
        if sx + qb.rect.width < 0 or sx > MARIO_SCREEN_W:
            return
        tile = sprites.get('used_block' if qb.used else 'qblock')
        self.screen.blit(tile, (sx, self._sy(qb.rect.y + qb.bump_offset)))

    # ── 파이프(굴뚝) ─────────────────────────────────────────────────────────

    def _draw_pipe(self, pipe: Pipe, scroll_x: int):
        sx = self._sx(pipe.x, scroll_x)
        if sx + pipe.width + PIPE_CAP_EXTRA < 0 or sx - PIPE_CAP_EXTRA > MARIO_SCREEN_W:
            return

        tw = TILE_SIZE
        cap_l = sprites.get('tile_pipe_cap_l')
        cap_r = sprites.get('tile_pipe_cap_r')
        body_l = sprites.get('tile_pipe_body_l')
        body_r = sprites.get('tile_pipe_body_r')

        # 캡 (머리): 몸통과 동일 x 정렬
        self.screen.blit(cap_l, (sx,      self._sy(pipe.y)))
        self.screen.blit(cap_r, (sx + tw, self._sy(pipe.y)))

        # 몸통: 캡 아래부터 바닥까지
        body_top = pipe.y + tw
        body_bottom = pipe.y + pipe.height
        y = body_top
        while y < body_bottom:
            self.screen.blit(body_l, (sx,      self._sy(y)))
            self.screen.blit(body_r, (sx + tw, self._sy(y)))
            y += tw

    # ── 마리오 ───────────────────────────────────────────────────────────────

    def _draw_mario(self, mario: Mario, scroll_x: int):
        # 무적 플리커
        if mario.invincible > 0 and (mario.invincible // 4) % 2 == 0:
            return

        sx = self._sx(mario.rect.x, scroll_x)
        flip = not mario.facing_right

        if mario.size == 'big':
            if not mario.on_ground:
                name = 'mario_bj'
            else:
                name = 'mario_b0' if mario.walk_frame == 0 else 'mario_b1'
        else:
            if not mario.on_ground:
                name = 'mario_sj'
            else:
                name = 'mario_s0' if mario.walk_frame == 0 else 'mario_s1'

        self.screen.blit(sprites.get(name, flip_h=flip), (sx, self._sy(mario.rect.y)))

    def _draw_mario_death(self, mario: Mario, scroll_x: int):
        import math
        sx = self._sx(mario.rect.x, scroll_x)
        cx = sx + mario.rect.width // 2
        cy = self._sy(mario.rect.y) + mario.rect.height // 2
        for angle in range(0, 360, 45):
            rad = math.radians(angle)
            ex = int(cx + 20 * math.cos(rad))
            ey = int(cy + 20 * math.sin(rad))
            pygame.draw.line(self.screen, (255, 220, 50), (cx, cy), (ex, ey), 3)
        pygame.draw.circle(self.screen, (255, 80, 80), (cx, cy), 10)

    # ── 굼바 ─────────────────────────────────────────────────────────────────

    def _draw_goomba(self, goomba: Goomba, scroll_x: int):
        sx = self._sx(goomba.rect.x, scroll_x)
        if sx + goomba.rect.width < 0 or sx > MARIO_SCREEN_W:
            return

        if goomba.squished:
            name = 'goomba_squish'
        else:
            name = 'goomba_0' if goomba.walk_frame == 0 else 'goomba_1'

        self.screen.blit(sprites.get(name), (sx, self._sy(goomba.rect.y)))

    # ── 버섯 ─────────────────────────────────────────────────────────────────

    def _draw_mushroom(self, mush: Mushroom, scroll_x: int):
        if mush.collected or not mush.alive:
            return
        sx = self._sx(mush.rect.x, scroll_x)
        if sx + mush.rect.width < 0 or sx > MARIO_SCREEN_W:
            return
        self.screen.blit(sprites.get('mushroom'), (sx, self._sy(mush.rect.y)))

    # ── 코인 ─────────────────────────────────────────────────────────────────

    def _draw_coin(self, coin: Coin, scroll_x: int):
        if coin.collected:
            return
        sx = self._sx(coin.rect.x, scroll_x)
        if sx + coin.rect.width < 0 or sx > MARIO_SCREEN_W:
            return
        frame_key = f'coin_f{coin.anim_frame}'
        self.screen.blit(sprites.get(frame_key), (sx, self._sy(coin.rect.y)))

    # ── 깃발 ─────────────────────────────────────────────────────────────────

    def _draw_flag(self, flag: Flag, scroll_x: int, flag_drop_y: int = 0):
        sx_pole = self._sx(flag.pole_rect.x, scroll_x)
        if sx_pole + 60 < 0 or sx_pole > MARIO_SCREEN_W:
            return

        tw = TILE_SIZE
        pole_tile = sprites.get('tile_pole')
        top_tile  = sprites.get('tile_flag_top')
        flag_l    = sprites.get('tile_flag_l')
        flag_r    = sprites.get('tile_flag_r')

        # 깃대 전체 (맨 위 장식 포함)
        pole_top = flag.pole_rect.y
        pole_bot = flag.pole_rect.y + flag.pole_rect.height
        self.screen.blit(top_tile, (sx_pole, self._sy(pole_top)))
        y = pole_top + tw
        while y < pole_bot:
            self.screen.blit(pole_tile, (sx_pole, self._sy(y)))
            y += tw

        # 깃발 (flag_drop_y로 내려감)
        flag_y = pole_top + flag_drop_y
        self.screen.blit(flag_l, (sx_pole - tw, self._sy(flag_y)))
        self.screen.blit(flag_r, (sx_pole,      self._sy(flag_y)))

    # ── 월드 텍스트 ──────────────────────────────────────────────────────────

    def _draw_world_texts(self, world_texts: list, scroll_x: int):
        for wx, wy, text, color in world_texts:
            sx = self._sx(wx, scroll_x)
            sy = self._sy(wy)
            if sx + 400 < 0 or sx > MARIO_SCREEN_W:
                continue
            if sy < HUD_HEIGHT or sy > MARIO_SCREEN_H:
                continue
            surf = self.font_hud.render(text, True, color)
            # 텍스트 뒤 반투명 검정 배경
            bg = pygame.Surface((surf.get_width() + 6, surf.get_height() + 4), pygame.SRCALPHA)
            bg.fill((0, 0, 0, 160))
            self.screen.blit(bg, (sx - 3, sy - 2))
            self.screen.blit(surf, (sx, sy))

    # ── 지하 출구 수평 파이프 ────────────────────────────────────────────────

    def _draw_underground_exit_pipe(self, warp_exit_pos: tuple, scroll_x: int):
        """'b' 위치 기준으로 가로 눕힌 굴뚝 3×2 타일 렌더."""
        wx, wy = warp_exit_pos
        tw = TILE_SIZE
        # 'b'가 파이프 오른쪽 끝 → 왼쪽으로 3타일 span
        start_x = wx - tw * 2
        top_y   = wy - tw

        top = ['tile_hpipe_top_l', 'tile_hpipe_top_m', 'tile_hpipe_top_r']
        bot = ['tile_hpipe_bot_l', 'tile_hpipe_bot_m', 'tile_hpipe_bot_r']
        for i, key in enumerate(top):
            sx = self._sx(start_x + i * tw, scroll_x)
            self.screen.blit(sprites.get(key), (sx, self._sy(top_y)))
        for i, key in enumerate(bot):
            sx = self._sx(start_x + i * tw, scroll_x)
            self.screen.blit(sprites.get(key), (sx, self._sy(wy)))

    # ── HUD ──────────────────────────────────────────────────────────────────

    def _draw_hud(self, mario: Mario, timer_frames: int, level_num: int):
        pygame.draw.rect(self.screen, HUD_BG, (0, 0, MARIO_SCREEN_W, HUD_HEIGHT))
        pygame.draw.line(self.screen, (40, 40, 160),
                         (0, HUD_HEIGHT - 1), (MARIO_SCREEN_W, HUD_HEIGHT - 1))

        time_sec = max(0, timer_frames // 60)
        time_color = (255, 80, 80) if time_sec <= 30 else HUD_TEXT
        size_mark = '★' if mario.size == 'big' else '♥'

        for text, color, x in [
            (f'SCORE {mario.score:06d}', HUD_TEXT, 10),
            (f'{size_mark}×{mario.lives}', (255, 120, 120), MARIO_SCREEN_W // 2 - 28),
            (f'LEVEL {level_num}', HUD_TEXT, MARIO_SCREEN_W - 200),
            (f'TIME {time_sec:03d}', time_color, MARIO_SCREEN_W - 80),
        ]:
            surf = self.font_hud.render(text, True, color)
            self.screen.blit(surf, (x, HUD_HEIGHT // 2 - surf.get_height() // 2))

    # ── 오버레이 ──────────────────────────────────────────────────────────────

    def _draw_overlay(self, lines: list[tuple[str, tuple, bool]]):
        ov = pygame.Surface((MARIO_SCREEN_W, MARIO_SCREEN_H), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 160))
        self.screen.blit(ov, (0, 0))
        cy = MARIO_SCREEN_H // 2 - len(lines) * 28
        for text, color, large in lines:
            font = self.font_overlay if large else self.font_overlay_sm
            surf = font.render(text, True, color)
            self.screen.blit(surf, (MARIO_SCREEN_W // 2 - surf.get_width() // 2, cy))
            cy += 54

    # ── 메인 렌더 ─────────────────────────────────────────────────────────────

    def render(self, mario: Mario, platforms, pipes, goombas, coins,
               flag, scroll_x: int, state: str, timer_frames: int,
               level_num: int, flag_drop_y: int = 0,
               question_blocks=None, mushrooms=None,
               camera_y: int = 0, underground: bool = False,
               warp_exit_pos=None, world_texts=None):

        self._camera_y = camera_y
        self._underground = underground
        self._draw_background(scroll_x)

        for plat in platforms:
            self._draw_platform(plat, scroll_x)

        if question_blocks:
            for qb in question_blocks:
                self._draw_question_block(qb, scroll_x)

        for pipe in pipes:
            self._draw_pipe(pipe, scroll_x)

        for coin in coins:
            self._draw_coin(coin, scroll_x)

        if mushrooms:
            for mush in mushrooms:
                self._draw_mushroom(mush, scroll_x)

        if underground and warp_exit_pos:
            self._draw_underground_exit_pipe(warp_exit_pos, scroll_x)

        if flag:
            self._draw_flag(flag, scroll_x, flag_drop_y)

        for goomba in goombas:
            if goomba.alive or goomba.squished:
                self._draw_goomba(goomba, scroll_x)

        if mario:
            if state == 'dead':
                self._draw_mario_death(mario, scroll_x)
            else:
                self._draw_mario(mario, scroll_x)

        if world_texts:
            self._draw_world_texts(world_texts, scroll_x)

        self._draw_hud(mario, timer_frames, level_num)

        if state == 'clear':
            self._draw_overlay([
                ('LEVEL CLEAR!', (255, 230, 50), True),
                (f'SCORE  {mario.score:06d}', (255, 255, 255), False),
                ('R : 다음 레벨    ESC : 런처', (190, 190, 190), False),
            ])
        elif state == 'gameover':
            self._draw_overlay([
                ('GAME OVER', (255, 70, 70), True),
                (f'FINAL SCORE  {mario.score:06d}', (255, 255, 255), False),
                ('R : 재시작    ESC : 런처', (190, 190, 190), False),
            ])
