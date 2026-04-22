"""
타일 문자:
  G = Ground (바닥, 화면 하단까지 채움)
  B = Brick (깨지지 않는 벽돌)
  D = Destructible Brick (빅 마리오가 머리로 치면 깨짐)
  Q = Question Block (? 블록, 점프로 버섯)
  C = Coin (공중 코인)
  E = Goomba (적)
  P = Pipe 왼쪽 상단 (2타일 너비, 지면까지 자동 연장)
  A = 워프 파이프 오른쪽 상단 (PA 쌍으로 사용, DOWN키로 지하 진입)
  X = 지하 벽 (바다색 고정 블록)
  a = 지하 진입 스폰 위치
  b = 지하 출구 (UP키로 지상 복귀)
  M = Mario 스폰
  F = Flag (골)
  _ = 빈칸
"""

SURFACE_ROWS = 10  # 행 0~9 = 지상, 행 10~ = 지하

# ─── 레벨별 텍스트 (col, row, 문자열, 색상RGB) ─────────────────────────────
# col/row는 타일 단위. 색상 생략 시 흰색.
LEVEL_1_TEXTS = [
    (2,  7, "← START!", (255, 255, 100)),
    (15, 5, "BONUS?",   (255, 180, 50)),
    (9,  12, "WELCOME TO THE UNDERGROUND", (100, 200, 255)),
]

LEVEL_2_TEXTS = [
    (9,  12, "못 꺠면 바보임 이거", (100, 200, 255)),
]

LEVEL_TEXTS = {1: LEVEL_1_TEXTS, 2: LEVEL_2_TEXTS}

# ─── 레벨 1 ─────────────────────────────────────────────────────────────────
LEVEL_1 = [
    #  0         1         2         3         4         5         6
    #  0123456789012345678901234567890123456789012345678901234567890123456
    "__________________________________________________________________",  # 0
    "_______________QQQQ____________CCC________________________________",  # 1
    "_______________________________DDD________________________________",  # 2
    "_________________________CC_______________________________________",  # 3
    "______CCCC______________DDDD___________C__C_______________________",  # 4
    "______BBBB_____________________________BDDB_______________________",  # 5
    "_______________PA_________P________________________________________", # 6  PA=워프파이프
    "__________________________________________________________________",  # 7
    "__M_____E____E_______E__________E___________E______E______________",  # 8
    "GGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGG  GGGGGGGGGGGGGGGGGGGGFGGGGGGGG",  # 9

    # ── 지하 방 (rows 10~20) ────────────────────────────────────────────
    "XXXX________________________",   # 10
    "XXXX________________________",  # 11
    "XXXXB_a_____BBBBBBBB________",  # 12
    "XXXXB_______________________",  # 13
    "XXXXB________CCCCCC_________",  # 14
    "XXXXB_______CCCCCCCC________",  # 15
    "XXXXB_______CCCCCCCC________",  # 16
    "XXXXB_______BBBBBBBB________",  # 17
    "XXXXB_______BBBBBBBB________",  # 18
    "XXXXB_______BBBBBBBB_______b",  # 19
    "GGGGGGGGGGGGGGGGGGGGGGGGGGGG",  # 20
]

# ─── 레벨 2 ─────────────────────────────────────────────────────────────────
LEVEL_2 = [
    #  0         1         2         3         4         5
    "________________________________________________________",  # 0
    "________________________________________________________",  # 1
    "_______QQQQ_____________QQQQ_____________DDD____________",  # 2
    "_______C__C_____________C__C______________C_____________",  # 3
    "________________________________________________________",  # 4
    "___DDDD___________________BBBB__________________________",  # 5
    "___C__C____P___P_____P____C__C________P_________________",  # 6
    "________________________________________________________",  # 7
    "_M_______EEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEE__",   # 8
    "GGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGF",  # 9
]

LEVELS = {1: LEVEL_1, 2: LEVEL_2}


def parse_level(level_num: int, tile_size: int, hud_height: int):
    """
    레벨 맵 파싱.
    반환: (mario, platforms, pipes, goombas, coins, flag, question_blocks, meta)
    meta = {
      'warp_entry':  (world_x, world_y) 또는 None  ← 'a' 위치
      'warp_exit':   (world_x, world_y) 또는 None  ← 'b' 위치
      'underground_camera_y': int                   ← 지하 진입 시 camera_y
    }
    """
    from mario.entities import Mario, Platform, Pipe, Goomba, Coin, Flag, QuestionBlock

    rows = LEVELS[level_num]
    surface_rows = SURFACE_ROWS
    # 지상 기준: 행 (surface_rows-1)이 지면
    ground_top_y = hud_height + (surface_rows - 1) * tile_size

    mario = None
    platforms: list[Platform] = []
    pipes: list[Pipe] = []
    goombas: list[Goomba] = []
    coins: list[Coin] = []
    flag = None
    question_blocks: list[QuestionBlock] = []

    warp_entry = None   # 'a' 위치
    warp_exit = None    # 'b' 위치
    last_pipe: Pipe | None = None

    for row_idx, row in enumerate(rows):
        layer = 1 if row_idx >= surface_rows else 0

        for col_idx, ch in enumerate(row):
            px = col_idx * tile_size
            py = hud_height + row_idx * tile_size

            if ch == 'G':
                h = hud_height + len(rows) * tile_size + 200 - py
                plat = Platform(px, py, tile_size, h, is_ground=True, layer=layer)
                plat.source = None
                platforms.append(plat)

            elif ch == 'F':
                h = hud_height + len(rows) * tile_size + 200 - py
                plat = Platform(px, py, tile_size, h, is_ground=True, layer=layer)
                plat.source = None
                platforms.append(plat)
                if layer == 0:
                    flag = Flag(px, ground_top_y)

            elif ch == 'B':
                plat = Platform(px, py, tile_size, tile_size, is_ground=False,
                                breakable=False, layer=layer)
                plat.source = None
                platforms.append(plat)

            elif ch == 'D':
                plat = Platform(px, py, tile_size, tile_size, is_ground=False,
                                breakable=True, layer=layer)
                plat.source = None
                platforms.append(plat)

            elif ch == 'X':
                plat = Platform(px, py, tile_size, tile_size, is_ground=False,
                                breakable=False, layer=layer, is_wall=True)
                plat.source = None
                platforms.append(plat)

            elif ch == 'Q':
                qb = QuestionBlock(px, py)
                question_blocks.append(qb)
                plat = Platform(px, py, tile_size, tile_size, is_ground=False, layer=layer)
                plat.source = qb
                platforms.append(plat)

            elif ch == 'P':
                pipe_h = ground_top_y - py
                if pipe_h > 0:
                    pipe = Pipe(px, py, pipe_h)
                    pipe.is_warp = False
                    pipes.append(pipe)
                    for p in pipe.to_platforms():
                        p.source = None
                        p.layer = layer
                        platforms.append(p)
                    last_pipe = pipe
                else:
                    last_pipe = None

            elif ch == 'A':
                # PA 쌍: last_pipe를 워프 파이프로 마킹
                if last_pipe is not None:
                    last_pipe.is_warp = True
                    # 캡 플랫폼(마지막으로 추가된 파이프 플랫폼 중 캡)에 warp_entry 마킹
                    for p in reversed(platforms):
                        if (hasattr(p, 'source') and p.source is None
                                and not p.is_ground
                                and p.rect.x <= last_pipe.cap_rect.x + tile_size
                                and p.rect.y == last_pipe.cap_rect.y):
                            p.is_warp_entry = True
                            break
                last_pipe = None

            elif ch == 'a':
                warp_entry = (px, py)

            elif ch == 'b':
                warp_exit = (px, py)

            elif ch == 'C':
                coins.append(Coin(px, py))

            elif ch == 'E':
                if layer == 0:
                    goombas.append(Goomba(px, py - Goomba.HEIGHT + tile_size))

            elif ch == 'M':
                mario = Mario(px, py - Mario.HEIGHT + tile_size)

            # 'P' 다음이 아닌 문자면 last_pipe 리셋
            if ch not in ('P', 'A'):
                last_pipe = None

    underground_camera_y = surface_rows * tile_size  # 10 * 32 = 320

    # 텍스트를 world 좌표로 변환
    raw_texts = LEVEL_TEXTS.get(level_num, [])
    world_texts = []
    for entry in raw_texts:
        col, row, text = entry[0], entry[1], entry[2]
        color = entry[3] if len(entry) > 3 else (255, 255, 255)
        wx = col * tile_size
        wy = hud_height + row * tile_size
        world_texts.append((wx, wy, text, color))

    meta = {
        'warp_entry': warp_entry,
        'warp_exit': warp_exit,
        'underground_camera_y': underground_camera_y,
        'texts': world_texts,
    }

    return mario, platforms, pipes, goombas, coins, flag, question_blocks, meta
