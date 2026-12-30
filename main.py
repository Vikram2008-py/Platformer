import asyncio
from pathlib import Path
import pygame

# Constants
SCREEN_WIDTH = 1000
SCREEN_HEIGHT = 500
TARGET_FPS = 90

START_POS = (500, 293)
MOVE_SPEED = 3.0      # Pixels per 90 Hz tick
JUMP_STRENGTH = -4.6  # Pixels per 90 Hz tick
GRAVITY = 0.1         # Pixels per 90 Hz tick^2

ASSETS_DIR = Path(__file__).resolve().parent / "assets" / "platformer"


def load_image(filename: str, size: tuple[int, int], alpha: bool = True) -> pygame.Surface:
    image = pygame.image.load(str(ASSETS_DIR / filename))
    image = image.convert_alpha() if alpha else image.convert()
    if image.get_size() != size:
        image = pygame.transform.smoothscale(image, size)
    return image


async def main() -> None:
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Platformer")
    clock = pygame.time.Clock()

    # Load assets (relative paths for web/Linux compatibility)
    background = load_image("background.png", (SCREEN_WIDTH, SCREEN_HEIGHT), alpha=False)
    platform0 = load_image("platform0.png", (600, 100), alpha=True)
    platform1 = load_image("platform1.png", (200, 50), alpha=True)
    platform2 = load_image("platform2.png", (200, 50), alpha=True)
    character = load_image("character.png", (70, 70), alpha=True)

    # Rectangles
    platform0_rect = platform0.get_rect(center=(500, 300))
    platform1_rect = platform1.get_rect(center=(300, 200))
    platform2_rect = platform2.get_rect(center=(700, 200))
    character_rect = character.get_rect(midbottom=START_POS)

    # (platform rect, walkable surface y-coordinate)
    platforms = [
        (platform0_rect, 293),
        (platform1_rect, 198),
        (platform2_rect, 195),
    ]

    # Physics state (tracked as floats for smooth framerate-independent movement)
    character_x = float(START_POS[0])
    character_bottom = float(START_POS[1])
    vertical_velocity = 0.0
    on_ground = True
    running = True

    def reset_player() -> None:
        nonlocal character_x, character_bottom, vertical_velocity, on_ground
        character_x = float(START_POS[0])
        character_bottom = float(START_POS[1])
        vertical_velocity = 0.0
        on_ground = True
        character_rect.midbottom = START_POS

    # Prime clock so first frame dt is accurate
    clock.tick(TARGET_FPS)

    while running:
        dt = clock.tick(TARGET_FPS) / 1000.0
        step = min(dt * TARGET_FPS, 3.0)  # Clamp spikes (e.g. tab switching)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                reset_player()

        # Horizontal movement (A/D or Left/Right)
        keys = pygame.key.get_pressed()
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            character_x -= MOVE_SPEED * step
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            character_x += MOVE_SPEED * step

        # Jumping (Space, W, or Up arrow)
        if (keys[pygame.K_SPACE] or keys[pygame.K_w] or keys[pygame.K_UP]) and on_ground:
            vertical_velocity = JUMP_STRENGTH
            on_ground = False

        # Vertical movement with midpoint gravity integration (consistent arc at 60/90/120 Hz)
        previous_bottom = character_bottom
        previous_velocity = vertical_velocity
        vertical_velocity += GRAVITY * step
        character_bottom += 0.5 * (previous_velocity + vertical_velocity) * step
        on_ground = False

        # One-way platform landing collision (prevents tunneling)
        if vertical_velocity >= 0:
            for plat_rect, surface_y in platforms:
                if plat_rect.left < character_x < plat_rect.right:
                    if previous_bottom <= surface_y <= character_bottom:
                        character_bottom = float(surface_y)
                        vertical_velocity = 0.0
                        on_ground = True
                        break

        character_rect.centerx = round(character_x)
        character_rect.bottom = round(character_bottom)

        # Respawn if the character falls off the screen
        if character_rect.top > SCREEN_HEIGHT:
            reset_player()

        # Drawing
        screen.blit(background, (0, 0))
        screen.blit(platform0, platform0_rect)
        screen.blit(platform1, platform1_rect)
        screen.blit(platform2, platform2_rect)
        screen.blit(character, character_rect)

        pygame.display.update()
        await asyncio.sleep(0)  # Yield control to browser event loop (pygbag)

    pygame.quit()


asyncio.run(main())
