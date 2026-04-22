"""
mario/sprites.py — 스프라이트 로더
우선순위: mario/assets/<name>.png 파일 → 없으면 내장 문자그리드 폴백

PNG 파일 규칙:
  - 경로: mario/assets/<스프라이트명>.png
  - 크기: 표시될 실제 픽셀 크기로 저장 (SCALE 배율 적용 전)
  - 투명도: RGBA PNG 권장

주요 스프라이트 크기 (NES픽셀 → 화면픽셀 at SCALE=2):
  타일류 16×16 → 32×32 | mario small 13×15 → 26×30
  mario big 13×28 → 26×56 | goomba 14×13 → 28×26
"""
import os
import json
import pygame

SCALE = 2  # NES 1픽셀 = 화면 SCALE×SCALE 픽셀

_ASSETS_DIR = os.path.join(os.path.dirname(__file__), 'assets')

_PAL = {
    '.': None,
    'D': (140,  44,   0),   # 모르타르 (어두운)
    'B': (200,  88,   0),   # 벽돌 오렌지
    'Q': (224, 156,   0),   # ? 블록 금색
    'q': (252, 200,  60),   # ? 블록 밝은 금색
    'b': (148,  68,   0),   # ? 블록 테두리
    'e': (120,  72,  16),   # used 블록 채움
    'n': (  0, 168,   0),   # 풀 녹색
    'N': (  0, 110,   0),   # 풀 어두운
    'w': (252, 252, 252),   # 흰색
    'R': (200,   0,   0),   # 마리오 빨강
    'K': (252, 188, 116),   # 마리오 피부
    'O': ( 80,  40,   0),   # 눈/콧수염 어두운
    'U': ( 24,  24, 252),   # 마리오 파랑 오버롤
    'W': (100,  60,   0),   # 마리오 갈색 신발
    'G': (172, 104,  28),   # 굼바 몸통
    'g': ( 88,  40,   0),   # 굼바 어두운
    'f': ( 60,  30,   0),   # 굼바 발
    'p': ( 20,  10,   0),   # 굼바 눈 윤곽 (거의 검정)
    'M': (220,   0,   0),   # 버섯 빨간 캡
    'H': (252, 220, 180),   # 버섯 줄기
}

_cache: dict = {}
_sheets: dict = {}       # 로드된 시트 Surface 캐시
_frames_cache: dict = {} # 로드된 frames JSON 캐시

# 시트 배경색 (파란 배경 시트용, 투명 PNG는 자동 무시됨)
_SHEET_BG = (0, 41, 140)


def _load_frames(frames_file: str) -> tuple[str, dict]:
    """mario/assets/<frames_file> JSON 로드 → (sheet_filename, {id_str: {x,y,w,h}})."""
    if frames_file not in _frames_cache:
        path = os.path.join(_ASSETS_DIR, frames_file)
        with open(path, encoding='utf-8') as f:
            data = json.load(f)
        _frames_cache[frames_file] = (data['file'], data['frames'])
    return _frames_cache[frames_file]


def _load_sprite_map() -> dict:
    """mario/assets/sprite_map.json 로드. {key: {frames_file, id, tw, th}}"""
    path = os.path.join(_ASSETS_DIR, 'sprite_map.json')
    with open(path, encoding='utf-8') as f:
        raw = json.load(f)
    return {k: v for k, v in raw.items() if not k.startswith('_')}


def _remove_sheet_bg(surf: pygame.Surface) -> pygame.Surface:
    """시트 배경색(파란색 계열) 픽셀을 투명하게 제거."""
    result = surf.copy()
    w, h = result.get_size()
    br, bg_c, bb = _SHEET_BG
    for y in range(h):
        for x in range(w):
            r, g, b, a = result.get_at((x, y))
            if a == 0:
                continue
            if abs(r - br) + abs(g - bg_c) + abs(b - bb) < 60:
                result.set_at((x, y), (r, g, b, 0))
    return result


def _load_from_sheet(sheet_file: str, sx: int, sy: int, sw: int, sh: int,
                     tw: int | None = None, th: int | None = None) -> pygame.Surface:
    """시트에서 크롭 → 배경 제거 → 목표 크기로 스케일."""
    if sheet_file not in _sheets:
        path = os.path.join(_ASSETS_DIR, sheet_file)
        _sheets[sheet_file] = pygame.image.load(path).convert_alpha()
    sheet = _sheets[sheet_file]
    raw = pygame.Surface((sw, sh), pygame.SRCALPHA)
    raw.blit(sheet, (0, 0), (sx, sy, sw, sh))
    cleaned = _remove_sheet_bg(raw)
    target_w = tw if tw is not None else sw * SCALE
    target_h = th if th is not None else sh * SCALE
    return pygame.transform.scale(cleaned, (target_w, target_h))


def _load_from_map(key: str) -> pygame.Surface | None:
    """sprite_map.json → frames JSON → 시트 크롭. 매핑 없으면 None."""
    sprite_map = _load_sprite_map()
    if key not in sprite_map:
        return None
    entry = sprite_map[key]
    sheet_file, frames = _load_frames(entry['frames_file'])
    frame_id = str(entry['id'])
    if frame_id not in frames:
        return None
    f = frames[frame_id]
    tw = entry.get('tw')
    th = entry.get('th')
    return _load_from_sheet(sheet_file, f['x'], f['y'], f['w'], f['h'], tw, th)


def _build(rows: list[str], scale: int = SCALE) -> pygame.Surface:
    h, w = len(rows), len(rows[0])
    surf = pygame.Surface((w * scale, h * scale), pygame.SRCALPHA)
    surf.fill((0, 0, 0, 0))
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            color = _PAL.get(ch)
            if color is not None:
                pygame.draw.rect(surf, color,
                                 (c * scale, r * scale, scale, scale))
    return surf


def get(name: str, flip_h: bool = False) -> pygame.Surface:
    """스프라이트 Surface 반환.
    우선순위: 시트 매핑 → assets PNG → 내장 문자그리드
    """
    key = (name, flip_h)
    if key not in _cache:
        # 1순위: sprite_map.json → frames JSON
        surf = _load_from_map(name)
        if surf is None:
            # 2순위: assets 폴더 PNG
            png_path = os.path.join(_ASSETS_DIR, f'{name}.png')
            if os.path.exists(png_path):
                raw = pygame.image.load(png_path).convert_alpha()
                if name in _DATA:
                    rows = _DATA[name]
                    surf = pygame.transform.scale(raw, (len(rows[0]) * SCALE, len(rows) * SCALE))
                else:
                    surf = raw
            else:
                # 3순위: 내장 문자그리드
                surf = _build(_DATA[name])
        if flip_h:
            surf = pygame.transform.flip(surf, True, False)
        _cache[key] = surf
    return _cache[key]


def export_all(out_dir: str = _ASSETS_DIR):
    """내장 문자그리드 스프라이트를 PNG로 내보내기 (편집 시작점용).
    이미 파일이 있으면 덮어쓰지 않는다.
    """
    os.makedirs(out_dir, exist_ok=True)
    for name, rows in _DATA.items():
        path = os.path.join(out_dir, f'{name}.png')
        if not os.path.exists(path):
            surf = _build(rows)
            pygame.image.save(surf, path)
            print(f'exported: {path}')


# ── 스프라이트 픽셀 데이터 ────────────────────────────────────────────────────
_DATA: dict[str, list[str]] = {

    # ── 벽돌 타일 (16×16 → 32×32) ────────────────────────────────────────────
    'brick': [
        "DDDDDDDDDDDDDDDD",
        "DBBBBBBDDBBBBBBD",
        "DBBBBBBDDBBBBBBD",
        "DBBBBBBDDBBBBBBD",
        "DDDDDDDDDDDDDDDD",
        "BBDDBBBBBBBDDBBB",
        "BBDDBBBBBBBDDBBB",
        "BBDDBBBBBBBDDBBB",
        "DDDDDDDDDDDDDDDD",
        "DBBBBBBDDBBBBBBD",
        "DBBBBBBDDBBBBBBD",
        "DBBBBBBDDBBBBBBD",
        "DDDDDDDDDDDDDDDD",
        "BBDDBBBBBBBDDBBB",
        "BBDDBBBBBBBDDBBB",
        "BBDDBBBBBBBDDBBB",
    ],

    # ── 지면 타일 (16×16 → 32×32) 상단 2줄 풀 ───────────────────────────────
    'ground': [
        "nnnnnnnnnnnnnnnn",
        "nNnnNnnnNnnnNnnn",
        "DDDDDDDDDDDDDDDD",
        "DBBBBBBDDBBBBBBD",
        "DBBBBBBDDBBBBBBD",
        "DBBBBBBDDBBBBBBD",
        "DDDDDDDDDDDDDDDD",
        "BBDDBBBBBBBDDBBB",
        "BBDDBBBBBBBDDBBB",
        "BBDDBBBBBBBDDBBB",
        "DDDDDDDDDDDDDDDD",
        "DBBBBBBDDBBBBBBD",
        "DBBBBBBDDBBBBBBD",
        "DBBBBBBDDBBBBBBD",
        "DDDDDDDDDDDDDDDD",
        "BBDDBBBBBBBDDBBB",
    ],

    # ── ? 블록 (16×16 → 32×32) ───────────────────────────────────────────────
    'qblock': [
        "bbbbbbbbbbbbbbbb",
        "bQQQQQQQQQQQQQQb",
        "bQQQQQQQQQQQQQQb",
        "bQQQQwwwwwQQQQQb",
        "bQQQwQQQQQwQQQQb",
        "bQQQQQQQQwQQQQQb",
        "bQQQQQQQwQQQQQQb",
        "bQQQQQQwQQQQQQQb",
        "bQQQQqQwQQQQQQQb",
        "bQQQQQQQQQQQQQQb",
        "bQQQQQQwwQQQQQQb",
        "bQQQQQQwwQQQQQQb",
        "bQQQQQQQQQQQQQQb",
        "bQQQQQQQQQQQQQQb",
        "bqQqQqQqQqQqQqQb",
        "bbbbbbbbbbbbbbbb",
    ],

    # ── used 블록 (16×16 → 32×32) ────────────────────────────────────────────
    'used_block': [
        "bbbbbbbbbbbbbbbb",
        "beeeeeeeeeeeeeeb",
        "beeeeeeeeeeeeeeb",
        "beeeeeeeeeeeeeeb",
        "beeeeeeeeeeeeeeb",
        "beeeeeeeeeeeeeeb",
        "beeeeeeeeeeeeeeb",
        "beeeeeeeeeeeeeeb",
        "beeeeeeeeeeeeeeb",
        "beeeeeeeeeeeeeeb",
        "beeeeeeeeeeeeeeb",
        "beeeeeeeeeeeeeeb",
        "beeeeeeeeeeeeeeb",
        "beeeeeeeeeeeeeeb",
        "beeeeeeeeeeeeeeb",
        "bbbbbbbbbbbbbbbb",
    ],

    # ── 마리오 small 프레임 0 — 서기 / 걷기 A (13×15 → 26×30) ───────────────
    'mario_s0': [
        ".....RRR.....",
        "....RRRRR....",
        "....RRRRR....",
        "...WWKKKWW...",
        "..WKKKKKKKW..",
        "..WKOKKKKKW..",
        "..WKKOOKKWW..",
        "....RRRRR....",
        "...RRRRRRR...",
        "..UURRRUURRR.",
        ".UUUUUUUUUU..",
        "..UUU...UUU..",
        "..UUU...UUU..",
        "..WWW...WWW..",
        ".WWWW...WWWW.",
    ],

    # ── 마리오 small 프레임 1 — 걷기 B (다리 교차) ───────────────────────────
    'mario_s1': [
        ".....RRR.....",
        "....RRRRR....",
        "....RRRRR....",
        "...WWKKKWW...",
        "..WKKKKKKKW..",
        "..WKOKKKKKW..",
        "..WKKOOKKWW..",
        "....RRRRR....",
        "...RRRRRRR...",
        "..UURRRUURRR.",
        ".UUUUUUUUUU..",
        ".UUU....UUUU.",
        "..UUUUUUUU...",
        "...WWWWWW....",
        "..WWWW.WWWW..",
    ],

    # ── 마리오 small 점프 ─────────────────────────────────────────────────────
    'mario_sj': [
        ".....RRR.....",
        "....RRRRR....",
        "....RRRRR....",
        "...WWKKKWW...",
        "..WKKKKKKKW..",
        "..WKOKKKKKW..",
        "..WKKOOKKWW..",
        "....RRRRR....",
        "...RRRRRRR...",
        "..UURRRUURRR.",
        ".UUUUUUUUUU..",
        ".UUUUUUUUUUU.",
        "..UUUUUUUUU..",
        "..WWWW.WWWW..",
        ".WWWWW.WWWWW.",
    ],

    # ── 마리오 big 프레임 0 — 서기 / 걷기 A (13×28 → 26×56) ─────────────────
    'mario_b0': [
        ".....RRR.....",
        "....RRRRR....",
        "...RRRRRRR...",
        "...RRRRRRR...",
        "...WWKKKWW...",
        "..WKKKKKKKW..",
        "..WKOKKKKKW..",
        "..WKKOOKKWW..",
        "..WKKKKKWWW..",
        "...RRRRRRR...",
        "...RRRRRRR...",
        "..RRRRRRRR...",
        ".UURRRUURRR..",
        ".UURRRUURRR..",
        ".UUUUUUUUUU..",
        ".UUUUUUUUUU..",
        "..RRRRRRRR...",
        "..RRRRRRRR...",
        ".UUUUUUUUUU..",
        ".UUUUUUUUUU..",
        "..UUU...UUU..",
        "..UUU...UUU..",
        "..UUU...UUU..",
        "..UUU...UUU..",
        "..WWW...WWW..",
        "..WWW...WWW..",
        ".WWWW...WWWW.",
        "WWWWW...WWWWW",
    ],

    # ── 마리오 big 프레임 1 — 걷기 B ─────────────────────────────────────────
    'mario_b1': [
        ".....RRR.....",
        "....RRRRR....",
        "...RRRRRRR...",
        "...RRRRRRR...",
        "...WWKKKWW...",
        "..WKKKKKKKW..",
        "..WKOKKKKKW..",
        "..WKKOOKKWW..",
        "..WKKKKKWWW..",
        "...RRRRRRR...",
        "...RRRRRRR...",
        "..RRRRRRRR...",
        ".UURRRUURRR..",
        ".UURRRUURRR..",
        ".UUUUUUUUUU..",
        ".UUUUUUUUUU..",
        "..RRRRRRRR...",
        "..RRRRRRRR...",
        ".UUUUUUUUUU..",
        ".UUUUUUUUUU..",
        ".UUU....UUUU.",
        "..UUUUUUUU...",
        "..UUUUUUUU...",
        "..UUUUUUUU...",
        "...WWWWWW....",
        "..WWWW.WWWW..",
        ".WWWWW.WWWWW.",
        "WWWWWW.WWWWWW",
    ],

    # ── 마리오 big 점프 ───────────────────────────────────────────────────────
    'mario_bj': [
        ".....RRR.....",
        "....RRRRR....",
        "...RRRRRRR...",
        "...RRRRRRR...",
        "...WWKKKWW...",
        "..WKKKKKKKW..",
        "..WKOKKKKKW..",
        "..WKKOOKKWW..",
        "..WKKKKKWWW..",
        "...RRRRRRR...",
        "...RRRRRRR...",
        "..RRRRRRRR...",
        ".UURRRUURRR..",
        ".UURRRUURRR..",
        ".UUUUUUUUUU..",
        ".UUUUUUUUUU..",
        "..RRRRRRRR...",
        "..RRRRRRRR...",
        ".UUUUUUUUUU..",
        ".UUUUUUUUUU..",
        ".UUUUUUUUUUU.",
        ".UUUUUUUUUUU.",
        "..UUUUUUUUU..",
        "..UUUUUUUUU..",
        "..WWWW.WWWW..",
        ".WWWWW.WWWWW.",
        "WWWWWW.WWWWWW",
        ".............",
    ],

    # ── 굼바 프레임 0 (14×13 → 28×26) ────────────────────────────────────────
    # 눈 윤곽: 'p'(거의 검정), 흰자: 'w', 눈동자: 'O'
    # 눈썹: 'p' 2px 두께로 \ / 대각선
    'goomba_0': [
        "..gggggggggg..",
        ".gGGGGGGGGGGg.",
        "gGGGGGGGGGGGGg",
        "gGppGGGGGGppGg",   # 눈썹 바깥쪽(높음) \ /
        "gGGppGGGGppGGg",   # 눈썹 안쪽(낮음)
        "gpwwwpGGpwwwpg",   # 눈 상단 — p 윤곽 + w 흰자
        "gpwOwpGGpwOwpg",   # 눈동자
        "gpwOwpGGpwOwpg",   # 눈동자
        "gpwwwpGGpwwwpg",   # 눈 하단
        ".gGGGGGGGGGGg.",
        "..GGGGGGGGGG..",
        "..fGGGGGGGff..",
        ".ffGGGGGGfff..",
    ],

    # ── 굼바 프레임 1 — 발 위치 다름 ─────────────────────────────────────────
    'goomba_1': [
        "..gggggggggg..",
        ".gGGGGGGGGGGg.",
        "gGGGGGGGGGGGGg",
        "gGppGGGGGGppGg",
        "gGGppGGGGppGGg",
        "gpwwwpGGpwwwpg",
        "gpwOwpGGpwOwpg",
        "gpwOwpGGpwOwpg",
        "gpwwwpGGpwwwpg",
        ".gGGGGGGGGGGg.",
        "..GGGGGGGGGG..",
        "..GGfGGGGfGG..",   # 발 위치 반대 스텝
        "..GGffGGffGG..",
    ],

    # ── 굼바 납작 (밟혔을 때) ─────────────────────────────────────────────────
    'goomba_squish': [
        "..............",
        "..............",
        "..............",
        "..............",
        "..............",
        "..............",
        "..............",
        "..gggggggggg..",
        ".gGGGGGGGGGGg.",
        "gpwpGGGGGpwpGg",   # 납작해진 눈 (p윤곽+흰자 1px)
        "gGGGGGGGGGGGGg",
        ".gGGGGGGGGGGg.",
        "ggGGGGGGGGGggg",
    ],

    # ── 버섯 (14×14 → 28×28) ─────────────────────────────────────────────────
    'mushroom': [
        "...MMMMMMMM...",
        "..MMMMMMMMMM..",
        ".MMwwMMMMwwMMM",
        ".MMwwMMMMwwMMM",
        ".MMMMMMMMMMMM.",
        "MMMMMMMMMMMMMM",
        ".MMMMMMMMMMMM.",
        "..HHHHHHHHHH..",
        "..HHHHHHHHHH..",
        ".HHHHHHHHHHHH.",
        "HHHHHHHHHHHHHH",
        ".HHHHHHHHHHHH.",
        "..HHHHHHHHHH..",
        "..............",
    ],
}
