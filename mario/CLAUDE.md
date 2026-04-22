# CLAUDE.md — mario/

슈퍼마리오 게임 패키지. 루트 `CLAUDE.md`의 런처 아키텍처도 함께 참고할 것.

## 파일 구성

| 파일 | 역할 |
|------|------|
| `mario_game.py` | `MarioGame(BaseGame)` — 상태 머신, 엔티티 목록 소유 |
| `mario_renderer.py` | NES 스타일 전체 렌더링 |
| `entities.py` | 모든 게임 오브젝트 클래스 정의 |
| `physics.py` | 플랫폼 충돌 해소, 굼바 AI |
| `level_data.py` | ASCII 타일 맵 → 엔티티 파싱 |
| `mario_constants.py` | 물리 튜닝값, NES 색상 팔레트, 크기 상수 |

## 게임 상태 머신 (`mario_game.py`)

```
playing ──(굼바/낙사/시간초과)──▶ dead ──(2초 후)──▶ playing (리스폰)
playing ──(목숨 0)─────────────▶ gameover
playing ──(깃발 터치)───────────▶ flag_slide ──(지면 도달)──▶ clear
```

`dead` / `flag_slide` 상태에서는 입력을 무시한다. `gameover` / `clear`에서는 R키만 처리.

## 엔티티 (`entities.py`)

| 클래스 | 주요 속성 |
|--------|----------|
| `Mario` | `size='small'|'big'`, `invincible`(프레임 카운터), `grow()`, `shrink()` |
| `Platform` | `is_ground`, `source`(QuestionBlock 역참조, 없으면 None) |
| `QuestionBlock` | `used`, `bump_offset`, `bump_timer` |
| `Mushroom` | `emerging`, `emerge_timer`, `collected`, `alive` |
| `Goomba` | `alive`, `squished`, `squish_timer`, `vel_x=-1.5` |
| `Pipe` | `to_platforms()` — 몸통 + 캡 두 Platform 반환 |

**Mario 크기 전환**: `grow()`는 rect를 바닥 고정으로 56px로 확장, `shrink()`는 30px로 축소하고 `invincible=120` 설정. 무적 중에는 굼바 데미지를 무시하고 렌더러에서 4프레임마다 플리커 처리.

## 물리 엔진 (`physics.py`)

**`resolve_platform_collision(entity, platforms, hud_height)`**
1. 수평 이동 (`round(vel_x)`) → 수평 충돌 해소
2. 수직 이동 (`round(vel_y)`) → 수직 충돌 해소
3. 발 아래 3px 탐침 rect로 `on_ground` 결정
4. 반환값: `ceiling_hits` — 상승 중 머리를 박은 플랫폼 목록

> `round()` 필수: `int(0.6) == 0`이면 낮은 속도가 누락되어 `on_ground`가 매 프레임 flicker한다.

**`ceiling_hits` 활용**: `mario_game._update_playing()`에서 반환값을 받아 `plat.source`가 있는 QuestionBlock을 활성화(버섯 스폰)한다.

**`Platform.source`**: `level_data.parse_level()`이 Q 타일을 파싱할 때 Platform에 `source=QuestionBlock` 참조를 심는다. 벽돌·파이프·지면 플랫폼은 `source=None`.

## 레벨 데이터 (`level_data.py`)

`parse_level(level_num, tile_size, hud_height)` 반환값:
```python
(mario, platforms, pipes, goombas, coins, flag, question_blocks)
```

타일 문자: `G`=바닥, `B`=벽돌, `Q`=? 블록, `P`=파이프(2타일 너비, 지면까지 자동 연장), `C`=코인, `E`=굼바, `M`=마리오 스폰, `F`=깃발.

레벨을 추가할 때는 `LEVELS` 딕셔너리에 새 ASCII 맵을 등록하고, 마지막 행은 반드시 G/F로 채워야 `ground_top_y` 계산이 맞다.

## 렌더러 (`mario_renderer.py`)

NES 원작 색상 팔레트 기반. `mario_constants.py`의 `QBLOCK_GOLD`, `MARIO_RED`, `MUSHROOM_RED` 등 참조.

`render()` 시그니처:
```python
def render(self, mario, platforms, pipes, goombas, coins,
           flag, scroll_x, state, timer_frames, level_num,
           flag_drop_y=0, question_blocks=None, mushrooms=None)
```

`_draw_platform()`은 `plat.source is not None`인 타일을 스킵한다 — QuestionBlock은 `_draw_question_block()`에서 별도로 그린다.

## 물리 튜닝값 (`mario_constants.py`)

| 상수 | 값 | 의미 |
|------|----|------|
| `GRAVITY` | 0.6 | px/frame² |
| `MAX_FALL_SPEED` | 14 | px/frame |
| `JUMP_VELOCITY` | -13 | px/frame (상향) |
| `MOVE_SPEED` | 3 | px/frame |
| `COYOTE_FRAMES` | 5 | 낭떠러지 끝 이후 점프 유예 |
| `JUMP_BUFFER_FRAMES` | 8 | 착지 전 점프 입력 기억 |
| `JUMP_CUT_VELOCITY` | -4 | 점프키 일찍 뗄 때 vel_y 클램프 |
