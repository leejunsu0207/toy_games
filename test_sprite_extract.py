"""
스프라이트 시트 좌표 추출 도구.

사용법:
  python test_sprite_extract.py [이미지경로] [출력JSON경로]

기본값:
  이미지: design/mario_design_sample/mario_characters.png
  출력:   mario/assets/mario_characters_frames.json

실행 후 mario/assets/preview/contact_sheet.png 에 전체 컨택트 시트(ID 표시) 저장.
"""
import pygame, json, os, sys, statistics

pygame.init()
pygame.display.set_mode((1, 1))

IMG = sys.argv[1] if len(sys.argv) > 1 else 'design/mario_design_sample/mario_characters.png'
OUT_JSON = sys.argv[2] if len(sys.argv) > 2 else 'mario/assets/mario_characters_frames.json'
OUT_DIR = 'mario/assets/preview'
os.makedirs(OUT_DIR, exist_ok=True)

sheet = pygame.image.load(IMG).convert_alpha()
W, H = sheet.get_size()
print(f'시트: {IMG}  크기: {W}x{H}')


def row_empty(y):
    for x in range(W):
        if sheet.get_at((x, y))[3] > 10:
            return False
    return True


def col_empty(x, y0, y1):
    for y in range(y0, y1):
        if sheet.get_at((x, y))[3] > 10:
            return False
    return True


# 행 구간 감지
rows = []
in_gap = True
for y in range(H):
    if row_empty(y):
        if not in_gap and rows:
            rows[-1][1] = y
        in_gap = True
    else:
        if in_gap:
            rows.append([y, H])
        in_gap = False

print(f'행 수: {len(rows)}')
for i, (y0, y1) in enumerate(rows):
    print(f'  행 {i}: y={y0}~{y1} (h={y1-y0})')

# 열 감지
raw_frames = []
for y0, y1 in rows:
    row_sprites = []
    in_gap = True
    cx = 0
    for x in range(W + 1):
        empty = (x == W) or col_empty(x, y0, y1)
        if empty:
            if not in_gap:
                row_sprites.append({'x': cx, 'y': y0, 'w': x - cx, 'h': y1 - y0})
            in_gap = True
        else:
            if in_gap:
                cx = x
            in_gap = False
    raw_frames.append(row_sprites)

# 비정상적으로 넓은 스프라이트 균등 분할
all_widths = [s['w'] for row in raw_frames for s in row]
unit_w = statistics.median(all_widths)

frames = []
idx = 0
for row_sprites in raw_frames:
    for s in row_sprites:
        ratio = s['w'] / unit_w
        n = round(ratio) if ratio >= 1.6 else 1
        if n > 1:
            part_w = s['w'] / n
            for k in range(n):
                x0 = s['x'] + round(k * part_w)
                x1 = s['x'] + round((k + 1) * part_w)
                frames.append({'id': idx, 'x': x0, 'y': s['y'], 'w': x1 - x0, 'h': s['h']})
                idx += 1
        else:
            frames.append({'id': idx, 'x': s['x'], 'y': s['y'], 'w': s['w'], 'h': s['h']})
            idx += 1

print(f'총 {len(frames)}개 스프라이트 감지')

# JSON 저장
out_data = {
    'file': os.path.basename(IMG),
    'size': [W, H],
    'frames': {str(f['id']): {'x': f['x'], 'y': f['y'], 'w': f['w'], 'h': f['h']} for f in frames}
}
with open(OUT_JSON, 'w', encoding='utf-8') as fp:
    json.dump(out_data, fp, indent=2)
print(f'JSON 저장: {OUT_JSON}')

# 컨택트 시트 생성 (ID 레이블 포함)
SCALE = 3
CELL_W, CELL_H = 64, 60
COLS = 20
ROWS = (len(frames) + COLS - 1) // COLS
font = pygame.font.SysFont('Arial', 9)

contact = pygame.Surface((COLS * CELL_W, ROWS * CELL_H), pygame.SRCALPHA)
contact.fill((30, 30, 30, 255))

for f in frames:
    col = f['id'] % COLS
    row = f['id'] // COLS
    cx = col * CELL_W
    cy = row * CELL_H

    s = pygame.Surface((f['w'], f['h']), pygame.SRCALPHA)
    s.blit(sheet, (0, 0), (f['x'], f['y'], f['w'], f['h']))
    sw = min(f['w'] * SCALE, CELL_W - 2)
    sh = min(f['h'] * SCALE, CELL_H - 12)
    if f['w'] > 0 and f['h'] > 0:
        scaled = pygame.transform.scale(s, (sw, sh))
        contact.blit(scaled, (cx + (CELL_W - sw) // 2, cy + 1))

    label = font.render(str(f['id']), True, (255, 220, 0))
    contact.blit(label, (cx + 2, cy + CELL_H - 11))

base_name = os.path.splitext(os.path.basename(IMG))[0]
contact_path = os.path.join(OUT_DIR, f'{base_name}_contact_sheet.png')
pygame.image.save(contact, contact_path)
print(f'컨택트 시트: {contact_path}')
