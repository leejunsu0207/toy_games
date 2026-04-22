import pygame
from constants import SCREEN_WIDTH, SCREEN_HEIGHT, FPS, BG_COLOR

TAB_HEIGHT = 50
PREVIEW_DESCRIPTIONS = {
    '테트리스': [
        '7가지 테트로미노 블록을 쌓아 라인을 제거하세요.',
        '',
        '조작: ←→ 이동  ↑/X 회전  Z 반시계회전',
        '      ↓ 소프트드롭  SPACE 하드드롭',
        '      P 일시정지   R 재시작',
        '      ESC 런처 복귀',
        '',
        '레벨 1 시작 → 10라인마다 레벨업 (최대 15)',
        '4줄 동시 제거 시 최대 점수 획득!',
    ],
    '슈퍼마리오': [
        '마리오를 조종해 골 깃발까지 도달하세요.',
        '',
        '조작: ←→ 이동  ↑/SPACE/Z 점프',
        '      R 재시작   ESC 런처 복귀',
        '',
        '굼바를 밟으면 +200점, 코인 수집 +100점',
        '목숨 3개 / 제한 시간 300초',
        '시간 초과 또는 목숨 소진 시 게임오버',
    ],
}


class Launcher:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption('게임 런처')
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.clock = pygame.time.Clock()

        self.font_tab = pygame.font.SysFont('malgun gothic', 20, bold=True)
        self.font_title = pygame.font.SysFont('malgun gothic', 36, bold=True)
        self.font_body = pygame.font.SysFont('malgun gothic', 18)
        self.font_hint = pygame.font.SysFont('malgun gothic', 16)

        self.tab_names = ['테트리스', '슈퍼마리오']
        self.selected_tab = 0
        self.active_game = None
        self._game_cache: dict = {}

    def _get_game(self, idx: int):
        if idx not in self._game_cache:
            if idx == 0:
                from tetris.tetris_game import TetrisGame
                self._game_cache[idx] = TetrisGame(self.screen)
            elif idx == 1:
                from mario.mario_game import MarioGame
                self._game_cache[idx] = MarioGame(self.screen)
        return self._game_cache[idx]

    def _launch_game(self):
        game = self._get_game(self.selected_tab)
        game.on_enter()
        self.active_game = game

    def _return_to_launcher(self):
        if self.active_game:
            self.active_game.on_exit()
            self.active_game = None

    def _handle_launcher_event(self, event: pygame.event.Event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_LEFT:
                self.selected_tab = (self.selected_tab - 1) % len(self.tab_names)
            elif event.key == pygame.K_RIGHT:
                self.selected_tab = (self.selected_tab + 1) % len(self.tab_names)
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self._launch_game()
            elif event.key == pygame.K_ESCAPE:
                pygame.quit()
                raise SystemExit
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if event.pos[1] < TAB_HEIGHT:
                tab_w = SCREEN_WIDTH // len(self.tab_names)
                clicked = event.pos[0] // tab_w
                if 0 <= clicked < len(self.tab_names):
                    self.selected_tab = clicked

    def _draw_tabs(self):
        tab_w = SCREEN_WIDTH // len(self.tab_names)
        for i, name in enumerate(self.tab_names):
            rect = pygame.Rect(i * tab_w, 0, tab_w, TAB_HEIGHT)
            is_active = (i == self.selected_tab)
            bg = (240, 240, 240) if is_active else (45, 45, 45)
            pygame.draw.rect(self.screen, bg, rect)
            # 탭 하단 강조선
            line_color = (80, 160, 255) if is_active else (60, 60, 60)
            pygame.draw.rect(self.screen, line_color, pygame.Rect(i * tab_w, TAB_HEIGHT - 3, tab_w, 3))
            # 탭 구분선
            if i > 0:
                pygame.draw.line(self.screen, (80, 80, 80), (i * tab_w, 0), (i * tab_w, TAB_HEIGHT))
            tc = (20, 20, 20) if is_active else (160, 160, 160)
            label = self.font_tab.render(name, True, tc)
            self.screen.blit(label, label.get_rect(center=rect.center))

    def _draw_launcher_screen(self):
        self.screen.fill((20, 20, 30))
        self._draw_tabs()

        game_name = self.tab_names[self.selected_tab]
        cy = TAB_HEIGHT + 60

        # 게임 타이틀
        title = self.font_title.render(game_name, True, (255, 255, 255))
        self.screen.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, cy))
        cy += title.get_height() + 20

        # 구분선
        pygame.draw.line(self.screen, (60, 60, 80),
                         (40, cy), (SCREEN_WIDTH - 40, cy), 1)
        cy += 20

        # 게임 설명
        for line in PREVIEW_DESCRIPTIONS.get(game_name, []):
            color = (200, 200, 200) if line else (80, 80, 80)
            surf = self.font_body.render(line, True, color)
            self.screen.blit(surf, (50, cy))
            cy += 26

        # 하단 안내
        hint_y = SCREEN_HEIGHT - 60
        pygame.draw.line(self.screen, (50, 50, 70),
                         (40, hint_y - 10), (SCREEN_WIDTH - 40, hint_y - 10), 1)
        hints = [
            ('← →', '게임 선택'),
            ('ENTER', '게임 시작'),
            ('ESC', '종료'),
        ]
        total_w = sum(self.font_hint.size(f'{k}: {v}  ')[0] for k, v in hints)
        x = (SCREEN_WIDTH - total_w) // 2
        for key, desc in hints:
            key_surf = self.font_hint.render(f'{key}: ', True, (100, 180, 255))
            desc_surf = self.font_hint.render(f'{desc}  ', True, (180, 180, 180))
            self.screen.blit(key_surf, (x, hint_y))
            x += key_surf.get_width()
            self.screen.blit(desc_surf, (x, hint_y))
            x += desc_surf.get_width()

    def run(self):
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    raise SystemExit

                if self.active_game:
                    action = self.active_game.handle_event(event)
                    if action == 'back':
                        self._return_to_launcher()
                    elif action == 'quit':
                        pygame.quit()
                        raise SystemExit
                else:
                    self._handle_launcher_event(event)

            if self.active_game:
                action = self.active_game.update()
                if action == 'back':
                    self._return_to_launcher()
                elif action == 'quit':
                    pygame.quit()
                    raise SystemExit
                self.active_game.draw(self.screen)
                pygame.display.flip()
            else:
                self._draw_launcher_screen()
                pygame.display.flip()

            self.clock.tick(FPS)
