import pygame
from sys import exit

pygame.init()

# Basics
SCREEN_WIDTH = 1000
SCREEN_HEIGHT = 500
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Platformer")
clock = pygame.time.Clock()

# Importing (raw strings avoid invalid escape sequences in Windows paths)
background = pygame.image.load(
    r"C:\Coding\Assets\Platformer\Floating Ruins Above the Clouds.png"
).convert()
platform0 = pygame.image.load(
    r"C:\Coding\Assets\Platformer\Floating Mossy Stone Battle Platform.png"
).convert_alpha()
platform1 = pygame.image.load(
    r"C:\Coding\Assets\Platformer\Floating Grass-Capped Stone Platform.png"
).convert_alpha()
platform2 = pygame.image.load(
    r"C:\Coding\Assets\Platformer\Floating Mossy Stone Platform.png"
).convert_alpha()
character = pygame.image.load(
    r"C:\Coding\Assets\Platformer\Brooding Purple Scarf Character.png"
).convert_alpha()

# Transformations
background = pygame.transform.scale(background, (SCREEN_WIDTH, SCREEN_HEIGHT))
platform0 = pygame.transform.scale(platform0, (600, 100))
platform1 = pygame.transform.scale(platform1, (200, 50))
platform2 = pygame.transform.scale(platform2, (200, 50))
character = pygame.transform.scale(character, (70, 70))

# Rectangles
platform0_rect = platform0.get_rect(center=(500, 300))
platform1_rect = platform1.get_rect(center=(300, 200))
platform2_rect = platform2.get_rect(center=(700, 200))
character_rect = character.get_rect(midbottom=(500, 293))

# (platform rect, walkable surface y-coordinate)
platforms = [
    (platform0_rect, 293),
    (platform1_rect, 198),
    (platform2_rect, 195),
]

# Physics & Variables
START_POS = (500, 293)
MOVE_SPEED = 3
JUMP_STRENGTH = -4.6
GRAVITY = 0.1

character_bottom = float(START_POS[1])  # Track as float so small velocities aren't truncated
vertical_velocity = 0.0
on_ground = True
running = True

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    # Horizontal movement
    keys = pygame.key.get_pressed()
    if keys[pygame.K_a]:
        character_rect.centerx -= MOVE_SPEED
    if keys[pygame.K_d]:
        character_rect.centerx += MOVE_SPEED

    # Jumping (works from any platform)
    if keys[pygame.K_SPACE] and on_ground:
        vertical_velocity = JUMP_STRENGTH
        on_ground = False

    # Vertical movement with gravity
    previous_bottom = character_bottom
    vertical_velocity += GRAVITY
    character_bottom += vertical_velocity
    on_ground = False

    # One-way platform landing collision (prevents tunneling through platforms)
    if vertical_velocity >= 0:
        for plat_rect, surface_y in platforms:
            if plat_rect.left < character_rect.centerx < plat_rect.right:
                if previous_bottom <= surface_y <= character_bottom:
                    character_bottom = float(surface_y)
                    vertical_velocity = 0.0
                    on_ground = True
                    break

    character_rect.bottom = round(character_bottom)

    # Respawn if the character falls off the screen
    if character_rect.top > SCREEN_HEIGHT:
        character_rect.midbottom = START_POS
        character_bottom = float(START_POS[1])
        vertical_velocity = 0.0
        on_ground = True

    # Drawing
    screen.blit(background, (0, 0))
    screen.blit(platform0, platform0_rect)
    screen.blit(platform1, platform1_rect)
    screen.blit(platform2, platform2_rect)
    screen.blit(character, character_rect)

    pygame.display.update()
    clock.tick(90)

pygame.quit()
exit()
