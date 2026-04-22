# CLAUDE.md

이 파일은 Claude Code(claude.ai/code)가 이 저장소에서 작업할 때 참고하는 안내 문서입니다.

## 실행 방법

```bash
python main.py
```

의존성: `pygame 2.5.x` (Python 3.10+). 설치: `pip install pygame`.

## 전체 구조

```
test_project/
├── main.py               # 진입점: Launcher().run() 한 줄
├── launcher.py           # pygame 라이프사이클 소유, 탭 UI, 게임 전환
├── base_game.py          # 게임 추상 인터페이스
├── constants.py          # 두 게임이 공유하는 상수
├── tetris/               # 테트리스 패키지 (tetris/CLAUDE.md 참조)
└── mario/                # 슈퍼마리오 패키지 (mario/CLAUDE.md 참조)
```

## 런처 아키텍처

**런처가 pygame 라이프사이클을 단독 소유한다.** `Launcher`(launcher.py)가 `pygame.init()`, `screen`, `clock`을 생성하고 메인 루프를 구동한다. 각 게임은 절대 `pygame.init()`을 호출하거나 창을 생성하지 않는다.

게임 인스턴스는 최초 탭 진입 시 한 번 생성되어 `_game_cache`에 보관된다. 탭 전환 시 `on_exit()` → `on_enter()` 순으로 호출된다.

**BaseGame 인터페이스** (`base_game.py`):

| 메서드 | 반환값 | 역할 |
|--------|--------|------|
| `handle_event(event)` | `None \| 'back' \| 'quit'` | 이벤트 처리 |
| `update()` | `None \| 'back' \| 'quit'` | 1프레임 로직 |
| `draw(screen)` | `None` | 렌더링 |
| `on_enter()` | `None` | 진입 시 초기화 |
| `on_exit()` | `None` | 복귀 시 정리 |

`'back'`을 반환하면 런처가 해당 게임을 종료하고 탭 선택 화면으로 돌아간다.

## 공유 상수 (`constants.py`)

`SCREEN_WIDTH=550`, `SCREEN_HEIGHT=700`, `FPS=60`. 테트리스 규칙값(`LOCK_DELAY`, `LINE_SCORES` 등)도 여기에 있다. 마리오는 `mario/mario_constants.py`에서 필요한 값만 재참조한다.
