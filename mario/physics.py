import pygame
from mario.entities import Mario, Goomba, Platform


def resolve_platform_collision(entity, platforms: list[Platform], hud_height: int = 0):
    """
    수평/수직 분리 충돌 처리. 천장 충돌한 플랫폼 리스트를 반환한다.
    반환값: ceiling_hits (list[Platform]) — ? 블록 트리거에 사용
    """
    active = [p for p in platforms if not getattr(p, 'broken', False)]

    # ── 1) 수평 이동 ─────────────────────────────────────────────────────────
    entity.rect.x += round(entity.vel_x)

    # ── 2) 수평 충돌 해소 ────────────────────────────────────────────────────
    for plat in active:
        if entity.rect.colliderect(plat.rect):
            if entity.vel_x > 0:
                entity.rect.right = plat.rect.left
            elif entity.vel_x < 0:
                entity.rect.left = plat.rect.right
            entity.vel_x = 0

    # ── 3) 수직 이동 ─────────────────────────────────────────────────────────
    entity.rect.y += round(entity.vel_y)

    # ── 4) 수직 충돌 해소 ────────────────────────────────────────────────────
    ceiling_hits = []
    for plat in active:
        if entity.rect.colliderect(plat.rect):
            if entity.vel_y >= 0:
                entity.rect.bottom = plat.rect.top
            else:
                entity.rect.top = plat.rect.bottom
                ceiling_hits.append(plat)
            entity.vel_y = 0

    # ── 5) 지면 프로브 → on_ground 결정 ──────────────────────────────────────
    probe = pygame.Rect(
        entity.rect.x + 2,
        entity.rect.bottom,
        entity.rect.width - 4,
        3,
    )
    entity.on_ground = any(probe.colliderect(p.rect) for p in active)
    return ceiling_hits


def check_mario_enemy(mario: Mario, goomba: Goomba) -> str | None:
    """
    'stomp'  → 마리오가 위에서 밟음
    'damage' → 옆/아래 충돌
    None     → 충돌 없음
    """
    if not mario.rect.colliderect(goomba.rect):
        return None
    # 마리오 하단이 굼바 중심보다 위에 있으면서 떨어지는 중이면 stomp
    if mario.vel_y > 0 and mario.rect.bottom <= goomba.rect.centery + 10:
        return 'stomp'
    return 'damage'


def update_goomba(goomba: Goomba, platforms: list[Platform]):
    if goomba.squished:
        goomba.squish_timer -= 1
        return

    # ── 수평 이동 ─────────────────────────────────────────────────────────────
    goomba.rect.x += round(goomba.vel_x)

    # 벽 충돌 → 방향 반전 (겹침 해소 포함)
    for plat in platforms:
        if goomba.rect.colliderect(plat.rect):
            goomba.flip_direction()
            # 겹침 해소: 반전 방향으로 이동
            if goomba.vel_x > 0:
                goomba.rect.left = plat.rect.right + 1
            else:
                goomba.rect.right = plat.rect.left - 1
            break

    # ── 낭떠러지 감지 → 방향 반전 ────────────────────────────────────────────
    foot_x = (goomba.rect.left - 2) if goomba.vel_x < 0 else (goomba.rect.right + 1)
    foot_probe = pygame.Rect(foot_x, goomba.rect.bottom, 2, 4)
    if not any(foot_probe.colliderect(p.rect) for p in platforms):
        goomba.flip_direction()

    # ── 단순 중력 + 착지 유지 ────────────────────────────────────────────────
    goomba.rect.y += 3
    for plat in platforms:
        if goomba.rect.colliderect(plat.rect):
            goomba.rect.bottom = plat.rect.top
            break

    goomba.on_ground = any(
        pygame.Rect(goomba.rect.x + 2, goomba.rect.bottom, goomba.rect.width - 4, 3)
        .colliderect(p.rect) for p in platforms
    )

    # 걷기 애니메이션
    goomba.walk_timer += 1
    if goomba.walk_timer >= 20:
        goomba.walk_timer = 0
        goomba.walk_frame = 1 - goomba.walk_frame
