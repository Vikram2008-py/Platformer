import asyncio
import math
import random
from pathlib import Path
import pygame

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
SCREEN_WIDTH = 1000
SCREEN_HEIGHT = 500
TARGET_FPS = 90

START_POS = (500, 293)
ASSETS_DIR = Path(__file__).resolve().parent / "assets" / "platformer"

# Agile movement tuning (values are per 90 Hz tick, scaled cleanly by dt)
MAX_RUN_SPEED = 4.6       # Crisp top run speed
GROUND_ACCEL = 0.85       # Snappy acceleration
GROUND_DECEL = 0.95       # Tight stopping
TURN_BOOST = 1.65         # Extra responsiveness when reversing direction
AIR_ACCEL = 0.62          # Strong mid-air steering
AIR_DRAG = 0.16           # Gentle air slowdown when no key held

# Jump physics
JUMP_STRENGTH = -5.6      # Primary jump velocity
DOUBLE_JUMP_STRENGTH = -5.2
RISE_GRAVITY = 0.135      # Lighter going up
FALL_GRAVITY = 0.19       # Snappier falling
MAX_FALL_SPEED = 10.5     # Terminal velocity
JUMP_CUT_MULT = 0.52      # Short-hop multiplier when jump released early
COYOTE_TIME = 0.11        # Seconds after leaving ledge you can still jump
JUMP_BUFFER_TIME = 0.12   # Seconds before landing a jump press is remembered
DROP_THROUGH_TIME = 0.22  # Seconds to pass through upper one-way platforms

# Dash physics
DASH_SPEED = 11.4
DASH_DURATION = 0.14      # Seconds
DASH_COOLDOWN = 0.45      # Seconds

# Sprite dimensions
CHAR_SIZE = (70, 70)
GUN_SIZE = (44, 19)
SCARF_NODES = 7
SCARF_SEGMENT_LEN = 6.2

# Blaster / Projectile tuning
FIRE_COOLDOWN = 0.16      # Seconds between shots
BULLET_SPEED = 15.0       # Speed per 90 Hz tick
BULLET_LIFETIME = 1.6     # Seconds before despawn
BULLET_MAX_COUNT = 32
INFINITY_COLORS = [
    (217, 70, 239),       # Power (Purple)
    (56, 189, 248),       # Space (Cyan)
    (239, 68, 68),        # Reality (Red)
    (249, 115, 22),       # Soul (Orange)
    (34, 197, 94),        # Time (Green)
    (253, 224, 71),       # Mind (Gold)
]


# ---------------------------------------------------------------------------
# Asset & Surface Helpers
# ---------------------------------------------------------------------------
def load_image(filename: str, size: tuple[int, int] | None = None, alpha: bool = True) -> pygame.Surface:
    image = pygame.image.load(str(ASSETS_DIR / filename))
    image = image.convert_alpha() if alpha else image.convert()
    if size is not None and image.get_size() != size:
        image = pygame.transform.smoothscale(image, size)
    return image


def make_ghost_tint(surface: pygame.Surface, color: tuple[int, int, int]) -> pygame.Surface:
    """Create a glowing silhouette copy for dash/double-jump afterimages."""
    tint = surface.copy()
    mask_surf = pygame.Surface(tint.get_size(), pygame.SRCALPHA)
    mask_surf.fill((*color, 255))
    tint.blit(mask_surf, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    return tint


def create_shadow_surface(width: int = 64, height: int = 16) -> pygame.Surface:
    surf = pygame.Surface((width, height), pygame.SRCALPHA)
    pygame.draw.ellipse(surf, (20, 14, 42, 95), (0, 0, width, height))
    pygame.draw.ellipse(surf, (15, 10, 35, 65), (width * 0.18, height * 0.2, width * 0.64, height * 0.6))
    return surf


def draw_rounded_panel(
    surface: pygame.Surface,
    rect: pygame.Rect,
    fill: tuple[int, int, int, int],
    border: tuple[int, int, int, int],
    radius: int = 10,
) -> None:
    panel = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(panel, fill, panel.get_rect(), border_radius=radius)
    pygame.draw.rect(panel, border, panel.get_rect(), width=1, border_radius=radius)
    surface.blit(panel, rect.topleft)


# ---------------------------------------------------------------------------
# Lightweight FX Structures
# ---------------------------------------------------------------------------
class Particle:
    __slots__ = ("x", "y", "vx", "vy", "size", "life", "max_life", "color", "gravity", "shrink")

    def __init__(
        self,
        x: float,
        y: float,
        vx: float,
        vy: float,
        size: float,
        life: float,
        color: tuple[int, int, int],
        gravity: float = 0.0,
        shrink: bool = True,
    ) -> None:
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.size = size
        self.life = life
        self.max_life = life
        self.color = color
        self.gravity = gravity
        self.shrink = shrink


class RingEffect:
    __slots__ = ("x", "y", "radius", "max_radius", "life", "max_life", "color", "flatten")

    def __init__(
        self,
        x: float,
        y: float,
        max_radius: float,
        life: float,
        color: tuple[int, int, int],
        flatten: float = 0.35,
    ) -> None:
        self.x = x
        self.y = y
        self.radius = 6.0
        self.max_radius = max_radius
        self.life = life
        self.max_life = life
        self.color = color
        self.flatten = flatten


class Afterimage:
    __slots__ = ("surf", "midbottom", "life", "max_life")

    def __init__(self, surf: pygame.Surface, midbottom: tuple[int, int], life: float = 0.17) -> None:
        self.surf = surf
        self.midbottom = midbottom
        self.life = life
        self.max_life = life


class Bullet:
    """Fast glowing Infinity-energy projectile fired from Thanos's blaster."""

    __slots__ = ("x", "y", "vx", "vy", "angle", "color", "life", "max_life", "trail")

    def __init__(
        self,
        x: float,
        y: float,
        angle: float,
        color: tuple[int, int, int],
        speed: float = BULLET_SPEED,
        life: float = BULLET_LIFETIME,
    ) -> None:
        self.x = x
        self.y = y
        self.angle = angle
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed
        self.color = color
        self.life = life
        self.max_life = life
        self.trail: list[tuple[float, float]] = [(x, y)]


class MuzzleFlash:
    __slots__ = ("x", "y", "angle", "color", "life", "max_life", "size")

    def __init__(
        self,
        x: float,
        y: float,
        angle: float,
        color: tuple[int, int, int],
        size: float = 16.0,
        life: float = 0.065,
    ) -> None:
        self.x = x
        self.y = y
        self.angle = angle
        self.color = color
        self.size = size
        self.life = life
        self.max_life = life


class FloatingPlatform:
    """One-way platform with optional gentle cloud-bobbing hover."""

    def __init__(
        self,
        image: pygame.Surface,
        center: tuple[int, int],
        surface_offset_y: int,
        bob_amp: float = 0.0,
        bob_speed: float = 0.0,
        bob_phase: float = 0.0,
        droppable: bool = False,
    ) -> None:
        self.image = image
        self.base_x = center[0]
        self.base_y = float(center[1])
        self.rect = image.get_rect(center=center)
        self.surface_offset_y = surface_offset_y
        self.bob_amp = bob_amp
        self.bob_speed = bob_speed
        self.bob_phase = bob_phase
        self.droppable = droppable
        self.surface_y = self.base_y + surface_offset_y
        self.delta_y = 0.0

    def update(self, elapsed: float) -> None:
        prev_surface = self.surface_y
        if self.bob_amp > 0:
            new_y = self.base_y + math.sin(elapsed * self.bob_speed + self.bob_phase) * self.bob_amp
            self.rect.centery = round(new_y)
            self.surface_y = new_y + self.surface_offset_y
        self.delta_y = self.surface_y - prev_surface


class ScarfTrail:
    """Flowing procedural ribbon anchored to the character's neck."""

    def __init__(self, start_x: float, start_y: float) -> None:
        self.nodes: list[list[float]] = [[start_x - i * SCARF_SEGMENT_LEN, start_y] for i in range(SCARF_NODES)]

    def reset(self, x: float, y: float, facing: int) -> None:
        for i in range(SCARF_NODES):
            self.nodes[i][0] = x - facing * i * SCARF_SEGMENT_LEN
            self.nodes[i][1] = y

    def update(self, anchor_x: float, anchor_y: float, vx: float, vy: float, facing: int, dt: float, elapsed: float) -> None:
        self.nodes[0][0] = anchor_x
        self.nodes[0][1] = anchor_y

        wind_x = -facing * 42.0 - vx * 24.0
        for i in range(1, SCARF_NODES):
            prev_x, prev_y = self.nodes[i - 1]
            node = self.nodes[i]

            flutter = math.sin(elapsed * 9.5 - i * 0.9) * (10.0 + abs(vx) * 6.0)
            node[0] += wind_x * dt * 2.2
            node[1] += (flutter - vy * 12.0 + 18.0) * dt * 1.4

            # Distance constraint keeps scarf smooth & cohesive
            dx = node[0] - prev_x
            dy = node[1] - prev_y
            dist = math.hypot(dx, dy)
            if dist > 0.001:
                scale = SCARF_SEGMENT_LEN / dist
                node[0] = prev_x + dx * scale
                node[1] = prev_y + dy * scale

    def draw(self, surface: pygame.Surface, ox: int = 0, oy: int = 0) -> None:
        # Glowing Infinity energy ribbon during dash
        for i in range(SCARF_NODES - 1):
            p1 = (round(self.nodes[i][0] + ox), round(self.nodes[i][1] + oy))
            p2 = (round(self.nodes[i + 1][0] + ox), round(self.nodes[i + 1][1] + oy))
            thickness = max(2, round(8.0 - i * 0.95))
            pygame.draw.line(surface, (168, 85, 247), p1, p2, thickness + 2)
        for i in range(SCARF_NODES - 1):
            p1 = (round(self.nodes[i][0] + ox), round(self.nodes[i][1] + oy))
            p2 = (round(self.nodes[i + 1][0] + ox), round(self.nodes[i + 1][1] + oy))
            thickness = max(2, round(5.5 - i * 0.7))
            color = (253, 224, 71) if i < 3 else (217, 70, 239)
            pygame.draw.line(surface, color, p1, p2, thickness)
        for i in range(SCARF_NODES - 2):
            p1 = (round(self.nodes[i][0] + ox), round(self.nodes[i][1] + oy))
            p2 = (round(self.nodes[i + 1][0] + ox), round(self.nodes[i + 1][1] + oy))
            pygame.draw.line(surface, (255, 250, 210), p1, p2, 1)


# ---------------------------------------------------------------------------
# Main Game Loop
# ---------------------------------------------------------------------------
async def main() -> None:
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Thanos Platformer")
    clock = pygame.time.Clock()

    # Load images (relative paths for web/Linux compatibility)
    background = load_image("background.png", (SCREEN_WIDTH, SCREEN_HEIGHT), alpha=False)
    platform0_img = load_image("platform0.png", (600, 100), alpha=True)
    platform1_img = load_image("platform1.png", (200, 50), alpha=True)
    platform2_img = load_image("platform2.png", (200, 50), alpha=True)

    # Load matched animation frames (idle, 4-frame walk cycle, jump, fall)
    idle_right = load_image("character.png", CHAR_SIZE, alpha=True)
    idle_left = pygame.transform.flip(idle_right, True, False)

    walk_right = [load_image(f"walk_{i}.png", alpha=True) for i in range(4)]
    walk_left = [pygame.transform.flip(s, True, False) for s in walk_right]

    jump_right = load_image("jump.png", alpha=True)
    jump_left = pygame.transform.flip(jump_right, True, False)

    fall_right = load_image("fall.png", alpha=True)
    fall_left = pygame.transform.flip(fall_right, True, False)

    # Pixel-art cosmic blaster (nearest-neighbor scale keeps crisp edges)
    gun_raw = pygame.image.load(str(ASSETS_DIR / "gun.png")).convert_alpha()
    gun_right = pygame.transform.scale(gun_raw, GUN_SIZE)
    gun_left_vflip = pygame.transform.flip(gun_right, False, True)

    # Tinted ghost silhouettes (Power Purple & Mind Gold) for dash & double jump
    ghost_violet_jump_r = make_ghost_tint(jump_right, (217, 110, 255))
    ghost_violet_jump_l = make_ghost_tint(jump_left, (217, 110, 255))
    ghost_violet_walk_r = [make_ghost_tint(s, (217, 110, 255)) for s in walk_right]
    ghost_violet_walk_l = [make_ghost_tint(s, (217, 110, 255)) for s in walk_left]
    ghost_cyan_jump_r = make_ghost_tint(jump_right, (253, 224, 71))
    ghost_cyan_jump_l = make_ghost_tint(jump_left, (253, 224, 71))
    shadow_base = create_shadow_surface(64, 16)

    # Platforms (offsets match original walkable surfaces: 293, 198, 195)
    platforms = [
        FloatingPlatform(platform0_img, (500, 300), surface_offset_y=-7, droppable=False),
        FloatingPlatform(platform1_img, (300, 200), surface_offset_y=-2, bob_amp=3.5, bob_speed=1.35, bob_phase=0.0, droppable=True),
        FloatingPlatform(platform2_img, (700, 200), surface_offset_y=-5, bob_amp=4.0, bob_speed=1.15, bob_phase=2.1, droppable=True),
    ]

    # Ambient sky motes drifting peacefully upward
    rng = random.Random(42)
    sky_motes = [
        [rng.uniform(0, SCREEN_WIDTH), rng.uniform(0, SCREEN_HEIGHT), rng.uniform(8, 22), rng.uniform(1.2, 2.8), rng.uniform(0, 6.28)]
        for _ in range(22)
    ]

    # Fonts & cached UI surfaces
    ui_font = pygame.font.Font(None, 22)
    key_font = pygame.font.Font(None, 18)
    title_font = pygame.font.Font(None, 20)

    def build_controls_hint() -> pygame.Surface:
        items = [
            ("A/D", "Move"),
            ("SPACE", "Jump ×2"),
            ("SHIFT", "Dash"),
            ("F/CLICK", "Shoot"),
            ("S", "Drop"),
            ("R", "Reset"),
        ]
        rendered = []
        total_w = 18
        for k, label in items:
            ks = key_font.render(k, True, (240, 232, 255))
            ls = ui_font.render(label, True, (215, 225, 248))
            rendered.append((ks, ls))
            total_w += ks.get_width() + 12 + ls.get_width() + 18
        surf = pygame.Surface((total_w, 34), pygame.SRCALPHA)
        draw_rounded_panel(surf, surf.get_rect(), (16, 18, 40, 165), (168, 139, 250, 120), radius=12)
        x = 12
        for ks, ls in rendered:
            badge = pygame.Rect(x, 7, ks.get_width() + 10, 20)
            pygame.draw.rect(surf, (109, 40, 217, 190), badge, border_radius=6)
            pygame.draw.rect(surf, (196, 165, 255, 160), badge, width=1, border_radius=6)
            surf.blit(ks, (badge.x + 5, badge.y + 4))
            x += badge.width + 6
            surf.blit(ls, (x, 9))
            x += ls.get_width() + 14
        return surf

    controls_hint = build_controls_hint()
    hud_bg = pygame.Surface((164, 74), pygame.SRCALPHA)
    draw_rounded_panel(hud_bg, hud_bg.get_rect(), (16, 18, 40, 175), (168, 139, 250, 130), radius=12)
    hud_jump_label = title_font.render("JUMP", True, (210, 200, 245))
    hud_dash_label = title_font.render("DASH", True, (210, 200, 245))
    hud_gun_label = title_font.render("GUN", True, (210, 200, 245))

    # Player state
    char_x = float(START_POS[0])
    char_bottom = float(START_POS[1])
    vx = 0.0
    vy = 0.0
    facing = 1
    on_ground = True
    current_platform: FloatingPlatform | None = platforms[0]

    # Agility timers & charges
    jumps_left = 2
    coyote_timer = 0.0
    jump_buffer_timer = 0.0
    drop_through_timer = 0.0
    dash_timer = 0.0
    dash_cooldown = 0.0
    dash_dir = 1
    dash_ghost_timer = 0.0
    air_dashes_left = 1

    # Animation state
    elapsed = 0.0
    run_phase = 0.0
    walk_anim_time = 0.0
    walk_frame_idx = 0
    last_contact_frame = -1
    step_dust_timer = 0.0
    scale_x = 1.0
    scale_y = 1.0
    tilt_angle = 0.0
    shake_timer = 0.0
    shake_mag = 0.0
    show_controls = True
    controls_alpha = 245.0
    has_moved = False

    scarf = ScarfTrail(char_x, char_bottom - 42)
    particles: list[Particle] = []
    rings: list[RingEffect] = []
    afterimages: list[Afterimage] = []
    bullets: list[Bullet] = []
    muzzle_flashes: list[MuzzleFlash] = []

    # Weapon state
    fire_cooldown = 0.0
    gun_recoil = 0.0
    gun_kick_angle = 0.0
    aim_angle = 0.0
    mouse_aim_active = False
    shot_color_idx = 0

    def add_shake(magnitude: float, duration: float = 0.12) -> None:
        nonlocal shake_mag, shake_timer
        if magnitude >= shake_mag:
            shake_mag = magnitude
            shake_timer = duration

    def spawn_dust(x: float, y: float, count: int, spread_vx: float = 2.4, color: tuple[int, int, int] = (238, 242, 255)) -> None:
        for _ in range(count):
            particles.append(
                Particle(
                    x=x + rng.uniform(-10, 10),
                    y=y - rng.uniform(1, 5),
                    vx=rng.uniform(-spread_vx, spread_vx),
                    vy=rng.uniform(-2.0, -0.35),
                    size=rng.uniform(3.0, 6.2),
                    life=rng.uniform(0.22, 0.42),
                    color=color,
                    gravity=0.04,
                )
            )

    def spawn_spark_burst(x: float, y: float, count: int, direction: int = 0) -> None:
        # 6 Infinity Stone colors (Power, Space, Reality, Soul, Time, Mind)
        for _ in range(count):
            base_vx = -direction * rng.uniform(1.8, 5.2) if direction else rng.uniform(-3.6, 3.6)
            particles.append(
                Particle(
                    x=x + rng.uniform(-8, 8),
                    y=y + rng.uniform(-10, 10),
                    vx=base_vx,
                    vy=rng.uniform(-2.6, 2.2),
                    size=rng.uniform(2.5, 5.0),
                    life=rng.uniform(0.18, 0.36),
                    color=rng.choice(INFINITY_COLORS),
                    gravity=0.03,
                )
            )

    def spawn_afterimage(surf: pygame.Surface, midbottom: tuple[int, int]) -> None:
        if len(afterimages) > 12:
            afterimages.pop(0)
        afterimages.append(Afterimage(surf, midbottom, life=0.17))

    def reset_player(with_effect: bool = True) -> None:
        nonlocal char_x, char_bottom, vx, vy, on_ground, current_platform
        nonlocal jumps_left, coyote_timer, jump_buffer_timer, drop_through_timer
        nonlocal dash_timer, dash_cooldown, air_dashes_left, scale_x, scale_y, tilt_angle
        char_x = float(START_POS[0])
        char_bottom = float(START_POS[1])
        vx = 0.0
        vy = 0.0
        on_ground = True
        current_platform = platforms[0]
        jumps_left = 2
        air_dashes_left = 1
        coyote_timer = COYOTE_TIME
        jump_buffer_timer = 0.0
        drop_through_timer = 0.0
        dash_timer = 0.0
        dash_cooldown = 0.0
        scale_x = 1.24
        scale_y = 0.78
        tilt_angle = 0.0
        scarf.reset(char_x - facing * 12, char_bottom - 38, facing)
        bullets.clear()
        muzzle_flashes.clear()
        if with_effect:
            rings.append(RingEffect(char_x, char_bottom - 20, 46, 0.32, (167, 139, 250), flatten=0.9))
            spawn_spark_burst(char_x, char_bottom - 28, 14)

    def get_gun_anchor(bounce_y: int = 0) -> tuple[float, float]:
        """Hand/shoulder pivot where Thanos holds the blaster."""
        return (char_x + facing * 10.0, char_bottom - 26.0 - bounce_y)

    def get_muzzle_pos(angle: float, bounce_y: int = 0, recoil_offset: float = 0.0) -> tuple[float, float]:
        """Compute exact cyan emitter tip coordinates for any aim angle."""
        ax, ay = get_gun_anchor(bounce_y)
        up_sign = 1.0 if math.cos(angle) >= 0 else -1.0
        cos_a = math.cos(angle)
        sin_a = math.sin(angle)
        forward = 31.0 - recoil_offset
        up = 4.0
        mx = ax + cos_a * forward + sin_a * up_sign * up
        my = ay + sin_a * forward - cos_a * up_sign * up
        return (mx, my)

    def fire_gun(angle: float, bounce_y: int = 0) -> None:
        nonlocal fire_cooldown, gun_recoil, gun_kick_angle, shot_color_idx, vx
        color = INFINITY_COLORS[shot_color_idx % len(INFINITY_COLORS)]
        shot_color_idx = (shot_color_idx + 1) % len(INFINITY_COLORS)

        mx, my = get_muzzle_pos(angle, bounce_y=bounce_y, recoil_offset=gun_recoil)
        if len(bullets) >= BULLET_MAX_COUNT:
            bullets.pop(0)
        bullets.append(Bullet(mx, my, angle, color))
        muzzle_flashes.append(MuzzleFlash(mx, my, angle, color))

        fire_cooldown = FIRE_COOLDOWN
        gun_recoil = 8.5
        gun_kick_angle = 13.0
        add_shake(2.2, 0.08)

        # Crisp micro kickback opposite the shot direction (subtle, feels punchy)
        if dash_timer <= 0:
            vx -= math.cos(angle) * (0.45 if on_ground else 0.75)

        # Muzzle sparks & tiny shockwave puff
        cos_a = math.cos(angle)
        sin_a = math.sin(angle)
        for _ in range(6):
            spread = rng.uniform(-0.45, 0.45)
            spd = rng.uniform(2.0, 5.2)
            pa = angle + spread
            particles.append(
                Particle(
                    x=mx,
                    y=my,
                    vx=math.cos(pa) * spd,
                    vy=math.sin(pa) * spd,
                    size=rng.uniform(2.2, 4.2),
                    life=rng.uniform(0.12, 0.24),
                    color=color if rng.random() < 0.7 else (255, 250, 225),
                    gravity=0.02,
                )
            )
        # Small smoke puff floating upward from the barrel
        particles.append(
            Particle(
                x=mx - cos_a * 4.0,
                y=my - sin_a * 4.0,
                vx=-cos_a * 0.6 + rng.uniform(-0.5, 0.5),
                vy=-rng.uniform(0.9, 1.8),
                size=rng.uniform(3.2, 5.0),
                life=rng.uniform(0.20, 0.34),
                color=(226, 220, 245),
                gravity=-0.02,
            )
        )
        rings.append(RingEffect(mx, my, 20, 0.16, color, flatten=0.95))

    def do_jump(is_double: bool) -> None:
        nonlocal vy, on_ground, current_platform, coyote_timer, jump_buffer_timer, jumps_left
        nonlocal scale_x, scale_y
        vy = DOUBLE_JUMP_STRENGTH if is_double else JUMP_STRENGTH
        on_ground = False
        current_platform = None
        coyote_timer = 0.0
        jump_buffer_timer = 0.0
        jumps_left = max(0, jumps_left - 1)
        scale_x = 0.78
        scale_y = 1.26
        if is_double:
            rings.append(RingEffect(char_x, char_bottom - 4, 38, 0.30, (253, 224, 71), flatten=0.35))
            spawn_spark_burst(char_x, char_bottom - 4, 14)
            spawn_afterimage(ghost_cyan_jump_r if facing == 1 else ghost_cyan_jump_l, (round(char_x), round(char_bottom)))
        else:
            spawn_dust(char_x, char_bottom, 7, spread_vx=2.6)

    def do_dash(direction: int) -> None:
        nonlocal dash_timer, dash_cooldown, dash_dir, vx, vy, on_ground, current_platform
        nonlocal scale_x, scale_y, air_dashes_left, dash_ghost_timer
        dash_dir = direction
        dash_timer = DASH_DURATION
        dash_cooldown = DASH_COOLDOWN
        dash_ghost_timer = 0.0
        if not on_ground:
            air_dashes_left = max(0, air_dashes_left - 1)
        vx = dash_dir * DASH_SPEED
        vy = 0.0
        scale_x = 1.32
        scale_y = 0.74
        add_shake(3.0, 0.11)
        spawn_spark_burst(char_x, char_bottom - 30, 11, direction=dash_dir)
        rings.append(RingEffect(char_x - dash_dir * 8, char_bottom - 28, 36, 0.24, (253, 224, 71), flatten=0.8))

    def get_current_shadow() -> tuple[float, float, float] | None:
        """Find closest platform surface directly beneath character for contact shadow."""
        best_y = None
        for plat in platforms:
            if plat.rect.left - 8 < char_x < plat.rect.right + 8:
                if plat.surface_y >= char_bottom - 2:
                    if best_y is None or plat.surface_y < best_y:
                        best_y = plat.surface_y
        if best_y is None:
            return None
        height = max(0.0, best_y - char_bottom)
        factor = max(0.22, 1.0 - height / 210.0)
        return (best_y, factor, factor * 0.9)

    def compute_pose_surface(base_surf: pygame.Surface) -> tuple[pygame.Surface, int]:
        """Apply squash/stretch, lean tilt, and run bounce cleanly anchored at feet."""
        bw, bh = base_surf.get_size()
        sw = max(24, round(bw * scale_x))
        sh = max(24, round(bh * scale_y))
        posed = pygame.transform.smoothscale(base_surf, (sw, sh))
        if abs(tilt_angle) > 0.4:
            posed = pygame.transform.rotozoom(posed, tilt_angle, 1.0)
        bounce_y = 0
        if on_ground and abs(vx) > 0.45 and dash_timer <= 0:
            bounce_y = round(abs(math.sin(run_phase)) * 4.5)
        return posed, bounce_y

    # Prime clock
    clock.tick(TARGET_FPS)
    running = True

    while running:
        dt = clock.tick(TARGET_FPS) / 1000.0
        dt = min(dt, 0.035)  # Prevent physics tunneling on tab switch
        step = dt * TARGET_FPS
        elapsed += dt

        # Update gently floating platforms first
        for plat in platforms:
            plat.update(elapsed)
        if on_ground and current_platform is not None:
            char_bottom = current_platform.surface_y

        # Events
        jump_just_pressed = False
        jump_just_released = False
        dash_just_pressed = False
        drop_just_pressed = False
        shoot_just_pressed = False
        mouse_shoot_event = False

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_SPACE, pygame.K_w, pygame.K_UP):
                    jump_just_pressed = True
                    has_moved = True
                elif event.key in (pygame.K_LSHIFT, pygame.K_RSHIFT, pygame.K_j, pygame.K_k, pygame.K_x):
                    dash_just_pressed = True
                    has_moved = True
                elif event.key in (pygame.K_f, pygame.K_z, pygame.K_e, pygame.K_l, pygame.K_RETURN):
                    shoot_just_pressed = True
                    mouse_aim_active = False
                    has_moved = True
                elif event.key in (pygame.K_s, pygame.K_DOWN):
                    drop_just_pressed = True
                elif event.key == pygame.K_r:
                    reset_player(with_effect=True)
                elif event.key in (pygame.K_h, pygame.K_TAB):
                    show_controls = not show_controls
            elif event.type == pygame.KEYUP:
                if event.key in (pygame.K_SPACE, pygame.K_w, pygame.K_UP):
                    jump_just_released = True
            elif event.type == pygame.MOUSEMOTION:
                mouse_aim_active = True
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                shoot_just_pressed = True
                mouse_shoot_event = True
                mouse_aim_active = True
                has_moved = True

        # Held movement input
        keys = pygame.key.get_pressed()
        move_dir = 0
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            move_dir -= 1
            has_moved = True
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            move_dir += 1
            has_moved = True
        if move_dir != 0 and dash_timer <= 0:
            facing = move_dir

        # Held shoot input (keyboard shoots straight; mouse aims at cursor)
        key_shoot_held = keys[pygame.K_f] or keys[pygame.K_z] or keys[pygame.K_e] or keys[pygame.K_l] or keys[pygame.K_RETURN]
        mouse_shoot_held = pygame.mouse.get_pressed()[0]
        if key_shoot_held:
            mouse_aim_active = False

        # Timers
        if jump_just_pressed:
            jump_buffer_timer = JUMP_BUFFER_TIME
        else:
            jump_buffer_timer = max(0.0, jump_buffer_timer - dt)

        if on_ground:
            coyote_timer = COYOTE_TIME
        else:
            coyote_timer = max(0.0, coyote_timer - dt)

        dash_cooldown = max(0.0, dash_cooldown - dt)
        drop_through_timer = max(0.0, drop_through_timer - dt)
        fire_cooldown = max(0.0, fire_cooldown - dt)
        gun_recoil = max(0.0, gun_recoil - dt * 52.0)
        gun_kick_angle = max(0.0, gun_kick_angle - dt * 95.0)

        # Drop through upper floating platforms
        if drop_just_pressed and on_ground and current_platform is not None and current_platform.droppable:
            drop_through_timer = DROP_THROUGH_TIME
            on_ground = False
            current_platform = None
            char_bottom += 3.0
            vy = max(vy, 1.4)
            scale_x = 0.88
            scale_y = 1.14
            spawn_dust(char_x, char_bottom, 5, spread_vx=1.8)

        # Trigger agile Dash
        if dash_just_pressed and dash_timer <= 0 and dash_cooldown <= 0 and (on_ground or air_dashes_left > 0):
            do_dash(move_dir if move_dir != 0 else facing)

        # Trigger Jump (supports coyote time + buffering + double jump)
        if jump_buffer_timer > 0 and dash_timer <= 0:
            if coyote_timer > 0:
                do_jump(is_double=False)
            elif jumps_left > 0:
                do_jump(is_double=True)

        # Variable jump height on early release
        if jump_just_released and vy < -1.6 and dash_timer <= 0:
            vy *= JUMP_CUT_MULT

        # Horizontal & vertical physics
        if dash_timer > 0:
            dash_timer -= dt
            dash_ghost_timer -= dt
            vx = dash_dir * DASH_SPEED
            vy = 0.0
            char_x += vx * step
            if dash_ghost_timer <= 0:
                dash_ghost_timer = 0.028
                if on_ground:
                    g_surf = ghost_violet_walk_r[walk_frame_idx] if dash_dir == 1 else ghost_violet_walk_l[walk_frame_idx]
                else:
                    g_surf = ghost_violet_jump_r if dash_dir == 1 else ghost_violet_jump_l
                spawn_afterimage(g_surf, (round(char_x), round(char_bottom)))
            if dash_timer <= 0:
                vx *= 0.48
        else:
            # Smooth acceleration / crisp turn-around / drag
            if move_dir != 0:
                accel = GROUND_ACCEL if on_ground else AIR_ACCEL
                if vx * move_dir < 0:
                    accel *= TURN_BOOST
                vx += move_dir * accel * step
                if abs(vx) > MAX_RUN_SPEED:
                    vx = math.copysign(MAX_RUN_SPEED, vx)
            else:
                decel = GROUND_DECEL if on_ground else AIR_DRAG
                if abs(vx) <= decel * step:
                    vx = 0.0
                else:
                    vx -= math.copysign(decel * step, vx)

            char_x += vx * step

            # Gravity with midpoint integration (snappier fall than rise)
            previous_bottom = char_bottom
            previous_vy = vy
            grav = RISE_GRAVITY if vy < 0 else FALL_GRAVITY
            vy = min(MAX_FALL_SPEED, vy + grav * step)
            char_bottom += 0.5 * (previous_vy + vy) * step

            was_on_ground = on_ground
            on_ground = False
            current_platform = None

            # One-way platform landing collision (prevents tunneling)
            if vy >= 0:
                for plat in platforms:
                    if plat.droppable and drop_through_timer > 0:
                        continue
                    if plat.rect.left < char_x < plat.rect.right:
                        if previous_bottom - 3.0 <= plat.surface_y <= char_bottom:
                            impact_speed = vy
                            char_bottom = plat.surface_y
                            vy = 0.0
                            on_ground = True
                            current_platform = plat
                            jumps_left = 2
                            air_dashes_left = 1
                            if not was_on_ground and impact_speed > 1.2:
                                squash = min(0.28, impact_speed * 0.036)
                                scale_x = 1.0 + squash
                                scale_y = 1.0 - squash * 0.88
                                spawn_dust(char_x, char_bottom, min(11, 4 + int(impact_speed)), spread_vx=2.8)
                                if impact_speed > 5.8:
                                    add_shake(2.6, 0.1)
                            break

        # Respawn if falling into the clouds
        if char_bottom - CHAR_SIZE[1] > SCREEN_HEIGHT + 25:
            reset_player(with_effect=True)

        # Animation updates (multi-frame walk cycle + jump/fall poses)
        speed_ratio = abs(vx) / MAX_RUN_SPEED
        if on_ground and abs(vx) > 0.45 and dash_timer <= 0:
            walk_fps = 6.5 + speed_ratio * 6.5
            walk_anim_time += dt * walk_fps
            walk_frame_idx = int(walk_anim_time) % 4
            run_phase += dt * (8.5 + speed_ratio * 7.5)
            # Sync footstep dust puffs to stride contact frames (0 and 2)
            if walk_frame_idx in (0, 2) and walk_frame_idx != last_contact_frame:
                last_contact_frame = walk_frame_idx
                particles.append(
                    Particle(
                        x=char_x - facing * 10 + rng.uniform(-3, 3),
                        y=char_bottom - 2,
                        vx=-facing * rng.uniform(0.6, 1.8),
                        vy=rng.uniform(-1.1, -0.3),
                        size=rng.uniform(2.5, 4.6),
                        life=rng.uniform(0.18, 0.30),
                        color=(235, 240, 255),
                        gravity=0.02,
                    )
                )
            elif walk_frame_idx not in (0, 2):
                last_contact_frame = -1
            target_tilt = -facing * 6.0 * speed_ratio
            target_sx = 1.0
            target_sy = 1.0
        elif dash_timer > 0:
            target_tilt = -dash_dir * 13.0
            target_sx = 1.18
            target_sy = 0.86
        elif not on_ground:
            walk_frame_idx = 0
            last_contact_frame = -1
            target_tilt = -vx * 1.4
            target_sx = 1.0 - min(0.08, abs(vy) * 0.01)
            target_sy = 1.0 + min(0.10, abs(vy) * 0.012)
        else:
            # Gentle idle breathing
            walk_frame_idx = 0
            walk_anim_time = 0.0
            last_contact_frame = -1
            breath = math.sin(elapsed * 3.1)
            target_tilt = 0.0
            target_sx = 1.0 - breath * 0.015
            target_sy = 1.0 + breath * 0.022

        # Smooth spring-like return toward target pose
        lerp_rate = min(1.0, dt * 15.0)
        scale_x += (target_sx - scale_x) * lerp_rate
        scale_y += (target_sy - scale_y) * lerp_rate
        tilt_angle += (target_tilt - tilt_angle) * min(1.0, dt * 14.0)

        # Flowing purple scarf anchored near character neck (blends with sprite scarf)
        neck_x = char_x - facing * 12
        neck_y = char_bottom - 38 - (round(abs(math.sin(run_phase)) * 3.5) if (on_ground and abs(vx) > 0.45) else 0)
        scarf.update(neck_x, neck_y, vx, vy, facing, dt, elapsed)

        # Update particles
        for p in particles[:]:
            p.life -= dt
            if p.life <= 0:
                particles.remove(p)
                continue
            p.vy += p.gravity * step
            p.x += p.vx * step
            p.y += p.vy * step

        # Current run bounce (shared between Thanos and his blaster)
        current_bounce_y = round(abs(math.sin(run_phase)) * 4.5) if (on_ground and abs(vx) > 0.45 and dash_timer <= 0) else 0

        # Update aim angle (follow cursor when mouse-aiming, else straight ahead)
        if mouse_aim_active or mouse_shoot_held or mouse_shoot_event:
            mx, my = pygame.mouse.get_pos()
            ax, ay = get_gun_anchor(current_bounce_y)
            dx = mx - ax
            dy = my - ay
            if dx * dx + dy * dy > 16.0:
                aim_angle = math.atan2(dy, dx)
                if (mouse_shoot_held or mouse_shoot_event) and dash_timer <= 0:
                    facing = 1 if dx >= 0 else -1
            else:
                aim_angle = 0.0 if facing == 1 else math.pi
        else:
            aim_angle = 0.0 if facing == 1 else math.pi

        # Fire blaster (single tap or hold for rapid cosmic shots)
        if (shoot_just_pressed or key_shoot_held or mouse_shoot_held) and fire_cooldown <= 0:
            fire_gun(aim_angle, bounce_y=current_bounce_y)

        # Update cosmic bullets
        for b in bullets[:]:
            b.life -= dt
            b.x += b.vx * step
            b.y += b.vy * step
            b.trail.append((b.x, b.y))
            if len(b.trail) > 6:
                b.trail.pop(0)
            if rng.random() < 0.35:
                particles.append(
                    Particle(
                        x=b.x + rng.uniform(-2, 2),
                        y=b.y + rng.uniform(-2, 2),
                        vx=-b.vx * 0.06 + rng.uniform(-0.5, 0.5),
                        vy=-b.vy * 0.06 + rng.uniform(-0.5, 0.5),
                        size=rng.uniform(1.8, 3.2),
                        life=rng.uniform(0.10, 0.20),
                        color=b.color,
                        gravity=0.0,
                    )
                )
            if b.life <= 0 or b.x < -60 or b.x > SCREEN_WIDTH + 60 or b.y < -60 or b.y > SCREEN_HEIGHT + 60:
                bullets.remove(b)

        for f in muzzle_flashes[:]:
            f.life -= dt
            if f.life <= 0:
                muzzle_flashes.remove(f)

        for r in rings[:]:
            r.life -= dt
            if r.life <= 0:
                rings.remove(r)
                continue
            progress = 1.0 - r.life / r.max_life
            r.radius = 6.0 + (r.max_radius - 6.0) * (1.0 - (1.0 - progress) ** 2)

        for a in afterimages[:]:
            a.life -= dt
            if a.life <= 0:
                afterimages.remove(a)

        # Ambient sky motes
        for m in sky_motes:
            m[1] -= m[2] * dt
            m[0] += math.sin(elapsed * 0.9 + m[4]) * 9.0 * dt
            if m[1] < -10:
                m[1] = SCREEN_HEIGHT + 10
                m[0] = rng.uniform(0, SCREEN_WIDTH)

        # Controls hint subtle fade after player starts moving
        target_alpha = 240.0 if show_controls and not has_moved else (155.0 if show_controls else 0.0)
        controls_alpha += (target_alpha - controls_alpha) * min(1.0, dt * 4.5)

        # Screen shake decay
        ox, oy = 0, 0
        if shake_timer > 0:
            shake_timer -= dt
            decay = max(0.0, shake_timer / 0.12)
            ox = round(rng.uniform(-1, 1) * shake_mag * decay)
            oy = round(rng.uniform(-1, 1) * shake_mag * decay)
            if shake_timer <= 0:
                shake_mag = 0.0

        # -------------------------------------------------------------------
        # Render Scene
        # -------------------------------------------------------------------
        screen.blit(background, (ox, oy))

        # Ambient drifting motes behind platforms
        for m in sky_motes:
            pygame.draw.circle(screen, (255, 250, 228), (round(m[0] + ox), round(m[1] + oy)), round(m[3]))

        # Platforms
        for plat in platforms:
            screen.blit(plat.image, (plat.rect.x + ox, plat.rect.y + oy))

        # Dynamic contact shadow on platform below player
        shadow_info = get_current_shadow()
        if shadow_info is not None:
            sy, s_scale, s_alpha = shadow_info
            sw = max(16, round(shadow_base.get_width() * s_scale))
            sh = max(5, round(shadow_base.get_height() * s_scale))
            sh_surf = pygame.transform.smoothscale(shadow_base, (sw, sh))
            sh_surf.set_alpha(round(205 * s_alpha))
            sh_rect = sh_surf.get_rect(center=(round(char_x + ox), round(sy + oy)))
            screen.blit(sh_surf, sh_rect)

        # Expanding shockwave rings (double jump / dash / respawn)
        for r in rings:
            alpha = max(0, round(220 * (r.life / r.max_life)))
            rw = max(4, round(r.radius * 2))
            rh = max(4, round(r.radius * 2 * r.flatten))
            ring_surf = pygame.Surface((rw + 4, rh + 4), pygame.SRCALPHA)
            pygame.draw.ellipse(ring_surf, (*r.color, alpha), (2, 2, rw, rh), width=3)
            screen.blit(ring_surf, ring_surf.get_rect(center=(round(r.x + ox), round(r.y + oy))))

        # Dash & double-jump ghost afterimages
        for a in afterimages:
            ghost = a.surf.copy()
            ghost.set_alpha(round(165 * (a.life / a.max_life)))
            g_rect = ghost.get_rect(midbottom=(a.midbottom[0] + ox, a.midbottom[1] + oy))
            screen.blit(ghost, g_rect)

        # Dust & spark particles
        for p in particles:
            ratio = max(0.0, p.life / p.max_life)
            radius = max(1, round(p.size * (ratio if p.shrink else 1.0)))
            ps = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(ps, (*p.color, round(230 * ratio)), (radius, radius), radius)
            screen.blit(ps, (round(p.x - radius + ox), round(p.y - radius + oy)))

        # Choose active sprite frame based on state (dash / jump / fall / walk / idle)
        if dash_timer > 0:
            base_char = (walk_right[walk_frame_idx] if facing == 1 else walk_left[walk_frame_idx]) if on_ground else (jump_right if facing == 1 else jump_left)
            scarf.draw(screen, ox, oy)  # Extra flowing trail during high-speed dash
        elif not on_ground:
            if vy < 0.35:
                base_char = jump_right if facing == 1 else jump_left
            else:
                base_char = fall_right if facing == 1 else fall_left
        elif abs(vx) > 0.45:
            base_char = walk_right[walk_frame_idx] if facing == 1 else walk_left[walk_frame_idx]
        else:
            base_char = idle_right if facing == 1 else idle_left

        # Character with subtle pose polish (squash/stretch, lean tilt, sprint bounce)
        posed_char, bounce_y = compute_pose_surface(base_char)
        char_rect = posed_char.get_rect(midbottom=(round(char_x + ox), round(char_bottom - bounce_y + oy)))
        screen.blit(posed_char, char_rect)

        # Pixel-art Cosmic Blaster anchored in Thanos's hand with recoil & aim rotation
        cos_a = math.cos(aim_angle)
        sin_a = math.sin(aim_angle)
        up_sign = 1.0 if cos_a >= 0 else -1.0
        kick_rad = math.radians(-gun_kick_angle * up_sign)
        render_angle = aim_angle + kick_rad

        ax, ay = get_gun_anchor(bounce_y)
        gun_forward = 10.0 - gun_recoil
        gun_up = 3.0
        gx = ax + math.cos(render_angle) * gun_forward + math.sin(render_angle) * up_sign * gun_up
        gy = ay + math.sin(render_angle) * gun_forward - math.cos(render_angle) * up_sign * gun_up

        gun_base = gun_right if cos_a >= 0 else gun_left_vflip
        gun_rot = pygame.transform.rotate(gun_base, -math.degrees(render_angle))
        gun_rect = gun_rot.get_rect(center=(round(gx + ox), round(gy + oy)))
        screen.blit(gun_rot, gun_rect)

        # Muzzle flashes (bright cosmic star burst at barrel tip)
        for f in muzzle_flashes:
            ratio = max(0.0, f.life / f.max_life)
            rad = max(3, round(f.size * (0.55 + 0.65 * ratio)))
            fs = pygame.Surface((rad * 4, rad * 4), pygame.SRCALPHA)
            fc = rad * 2
            alpha_outer = round(210 * ratio)
            alpha_inner = round(255 * ratio)
            pygame.draw.circle(fs, (*f.color, alpha_outer), (fc, fc), rad)
            pygame.draw.circle(fs, (255, 252, 232, alpha_inner), (fc, fc), max(2, rad // 2))
            # Directional flare spike along shot line
            tip_x = fc + round(math.cos(f.angle) * rad * 1.8)
            tip_y = fc + round(math.sin(f.angle) * rad * 1.8)
            pygame.draw.line(fs, (255, 252, 232, alpha_inner), (fc, fc), (tip_x, tip_y), max(2, round(4 * ratio)))
            screen.blit(fs, fs.get_rect(center=(round(f.x + ox), round(f.y + oy))))

        # Cosmic Infinity bullets & energy trails
        for b in bullets:
            if len(b.trail) >= 2:
                for i in range(len(b.trail) - 1):
                    t_ratio = (i + 1) / len(b.trail)
                    p1 = (round(b.trail[i][0] + ox), round(b.trail[i][1] + oy))
                    p2 = (round(b.trail[i + 1][0] + ox), round(b.trail[i + 1][1] + oy))
                    width = max(1, round(6 * t_ratio))
                    pygame.draw.line(screen, b.color, p1, p2, width)
            bx = round(b.x + ox)
            by = round(b.y + oy)
            # Soft outer glow halo
            glow = pygame.Surface((24, 24), pygame.SRCALPHA)
            pygame.draw.circle(glow, (*b.color, 115), (12, 12), 10)
            pygame.draw.circle(glow, (*b.color, 215), (12, 12), 6)
            screen.blit(glow, (bx - 12, by - 12))
            # Crisp elongated bright core bolt
            tail_x = round(bx - math.cos(b.angle) * 11)
            tail_y = round(by - math.sin(b.angle) * 11)
            pygame.draw.line(screen, b.color, (tail_x, tail_y), (bx, by), 5)
            pygame.draw.line(screen, (255, 253, 240), (tail_x, tail_y), (bx, by), 2)
            pygame.draw.circle(screen, (255, 255, 248), (bx, by), 3)

        # -------------------------------------------------------------------
        # Minimalist HUD (Jump pips + Dash cooldown bar + Controls pill)
        # -------------------------------------------------------------------
        screen.blit(hud_bg, (16, 16))
        screen.blit(hud_jump_label, (28, 25))
        # Jump pips styled like Power & Mind Infinity Stones
        pip_colors = [(217, 70, 239), (253, 224, 71)]
        for i in range(2):
            cx = 86 + i * 24
            cy = 32
            if i < jumps_left:
                pygame.draw.circle(screen, pip_colors[i], (cx, cy), 7)
                pygame.draw.circle(screen, (255, 252, 230), (cx - 2, cy - 2), 2)
            else:
                pygame.draw.circle(screen, (52, 46, 78), (cx, cy), 7)
                pygame.draw.circle(screen, (120, 108, 160), (cx, cy), 7, width=1)

        screen.blit(hud_dash_label, (28, 45))
        bar_rect = pygame.Rect(79, 47, 86, 10)
        pygame.draw.rect(screen, (42, 38, 68), bar_rect, border_radius=5)
        dash_ready_ratio = 1.0 if dash_cooldown <= 0 else max(0.0, 1.0 - dash_cooldown / DASH_COOLDOWN)
        fill_w = round((bar_rect.width - 2) * dash_ready_ratio)
        if fill_w > 0:
            bar_color = (105, 225, 255) if (dash_cooldown <= 0 and (on_ground or air_dashes_left > 0)) else (139, 92, 246)
            pygame.draw.rect(screen, bar_color, (bar_rect.x + 1, bar_rect.y + 1, fill_w, bar_rect.height - 2), border_radius=4)
        pygame.draw.rect(screen, (150, 128, 225), bar_rect, width=1, border_radius=5)

        screen.blit(hud_gun_label, (28, 65))
        gun_bar = pygame.Rect(79, 67, 86, 10)
        pygame.draw.rect(screen, (42, 38, 68), gun_bar, border_radius=5)
        gun_ready_ratio = 1.0 if fire_cooldown <= 0 else max(0.0, 1.0 - fire_cooldown / FIRE_COOLDOWN)
        gun_fill_w = round((gun_bar.width - 2) * gun_ready_ratio)
        next_shot_color = INFINITY_COLORS[shot_color_idx % len(INFINITY_COLORS)]
        if gun_fill_w > 0:
            pygame.draw.rect(screen, next_shot_color, (gun_bar.x + 1, gun_bar.y + 1, gun_fill_w, gun_bar.height - 2), border_radius=4)
        pygame.draw.rect(screen, (150, 128, 225), gun_bar, width=1, border_radius=5)

        if controls_alpha > 4:
            hint_copy = controls_hint.copy()
            hint_copy.set_alpha(round(controls_alpha))
            screen.blit(hint_copy, (16, SCREEN_HEIGHT - 48))

        pygame.display.update()
        await asyncio.sleep(0)

    pygame.quit()


asyncio.run(main())
