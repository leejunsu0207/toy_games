import unittest

import pygame


class MarioLoader:
    def __init__(self, sheet_path):
        # 1. 이미지 로드 및 배경 투명화 처리
        self.sheet = pygame.image.load(sheet_path).convert()
        # 시트의 배경색(흰색)을 투명하게 설정
        self.sheet.set_colorkey((255, 255, 255))

        self.tile_size = 16
        self.padding = 1  # 스프라이트 사이의 간격
        self.mario_walk_frames = []

        self._extract_walking_frames()

    def _extract_walking_frames(self):
        # 시트 분석 결과 예상 보정치
        start_x = 29    # 첫 번째 마리오가 시작되는 실제 x 좌표 (0이 아닐 확률이 높음)
        start_y = 0
        tile_w = 19    # 추출할 가로 크기
        tile_h = 18    # 추출할 세로 크기
        gap_x = 15     # 다음 마리오까지의 실제 거리 (16 + padding)

        for i in range(4):
            # i번째 마리오의 정확한 왼쪽 상단 x 좌표 계산
            x = start_x + (i * gap_x)
            y = start_y

            try:
                rect = pygame.Rect(x, y, tile_w, tile_h)
                frame = self.sheet.subsurface(rect)

                scaled_frame = pygame.transform.scale(frame, (32, 32))
                self.mario_walk_frames.append(scaled_frame)
            except ValueError:
                # 시트 범위를 벗어날 경우 대비
                print(f"Frame {i} is out of bounds at x={x}")

    def get_walk_animation(self):
        return self.mario_walk_frames


if __name__ == '__main__':
    # 1. Pygame 초기화 (반드시 필요)
    pygame.init()
    screen = pygame.display.set_mode((400, 200))
    pygame.display.set_caption("Mario Sprite Test")
    clock = pygame.time.Clock()

    # 2. 로더 생성 (경로는 본인의 환경에 맞게 수정)
    try:
        loader = MarioLoader("design/mario_design_sample/mario.png")
        frames = loader.get_walk_animation()
    except Exception as e:
        print(f"파일을 불러오는데 실패했습니다: {e}")
        pygame.quit()
        exit()

    # 3. 테스트 루프 (화면에 그려서 확인)
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        screen.fill((100, 100, 100))  # 배경색 (회색)

        # 추출된 프레임들을 가로로 나열해서 그리기
        for i, frame in enumerate(frames):
            screen.blit(frame, (50 + i * 70, 80))

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()
