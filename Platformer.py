import pygame
from sys import exit

pygame.init()

# Basics
screen = pygame.display.set_mode((1000, 500))
fps = pygame.time.Clock()

# Importing
background = pygame.image.load("C:\Coding\Assets\Platformer\Floating Ruins Above the Clouds.png").convert_alpha()
platform0 = pygame.image.load("C:\Coding\Assets\Platformer\Floating Mossy Stone Battle Platform.png").convert_alpha()
platform1 = pygame.image.load("C:\Coding\Assets\Platformer\Floating Grass-Capped Stone Platform.png").convert_alpha()
platform2 = pygame.image.load("C:\Coding\Assets\Platformer\Floating Mossy Stone Platform.png")
Character = pygame.image.load("C:\Coding\Assets\Platformer\Brooding Purple Scarf Character.png")

# Transformations
background = pygame.transform.scale(background, (1000, 500))
platform0 = pygame.transform.scale(platform0, (600, 100))
platform1 = pygame.transform.scale(platform1, (200, 50))
platform2 = pygame.transform.scale(platform2, (200, 50))
Character = pygame.transform.scale (Character, (70, 70))

# Rectangles
platform0_rect = platform0.get_rect(center = (500, 300))
platform1_rect = platform1.get_rect(center = (300, 200 ))
platform2_rect = platform2.get_rect(center = (700, 200))
Character_rect = Character.get_rect(midbottom = (500, 293))

# Variables
game = True
vertical_velocity = 0
gravity = 0

while game:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            exit()

    keys = pygame.key.get_pressed()
    if keys[pygame.K_a]:
        Character_rect.centerx -= 3 
    if keys[pygame.K_d]:
        Character_rect.centerx += 3
    if Character_rect.bottom == 293 and 200 < Character_rect.centerx < 800 :
        gravity = 0
        if keys[pygame.K_SPACE]:
            gravity = -4.6
    if Character_rect.bottom < 293:
        gravity += 0.1
    if (not 200 < Character_rect.centerx < 800) or (Character_rect.bottom > 294):
        gravity += 0.1
    if Character_rect.bottom == 195 and 600 < Character_rect.centerx < 800 :
        Character_rect.bottom = 195
        gravity = 0
    if Character_rect.bottom == 198 and 200 < Character_rect.centerx < 400 :
        Character_rect.bottom = 198
        gravity = 0

    Character_rect.bottom += gravity
    screen.blit(background, (0, 0))
    screen.blit(platform0 , platform0_rect)
    screen.blit(platform1, platform1_rect)
    screen.blit(platform2, platform2_rect)
    screen.blit(Character, Character_rect)
    fps.tick(90)
    pygame.display.update()
