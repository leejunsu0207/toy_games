"""
mario/sprites.py — 스프라이트 로더
sprite_map.json → <name>_frames.json → 시트 PNG 크롭 방식으로 스프라이트를 로드한다.
"""
import os
import json
import pygame

_ASSETS_DIR = os.path.join(os.path.dirname(__file__), 'assets')

_cache: dict = {}
_sheets: dict = {}
_frames_cache: dict = {}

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
    target_w = tw if tw is not None else sw * 2
    target_h = th if th is not None else sh * 2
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


def get(name: str, flip_h: bool = False) -> pygame.Surface:
    """스프라이트 Surface 반환. sprite_map.json 기반."""
    key = (name, flip_h)
    if key not in _cache:
        surf = _load_from_map(name)
        if surf is None:
            raise KeyError(f"sprite not found in sprite_map.json: {name!r}")
        if flip_h:
            surf = pygame.transform.flip(surf, True, False)
        _cache[key] = surf
    return _cache[key]
