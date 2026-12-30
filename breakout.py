import pygame
from sys import exit
import random
import time

pygame.init()

# functions
def generate_blocks():
    blocks = []

    for i in range(9):
        for j in range(5):
            random_tile = random.choice(
                [new_block1, new_block2, new_block3]
            )
            block_rect = random_tile.get_rect(
                center=(90 + 100*i, 10 + 50*j)
            )
            blocks.append((random_tile, block_rect))

    return blocks

# Ball movement
horizontal = random.choice([-4, -3, -2, -1, 1, 2, 3, 4])
vertical = 3

# Basics
Screen = pygame.display.set_mode((1000, 500))
fps = pygame.time.Clock()
Game = False

# Assets
Background = pygame.image.load("C:\Coding\Assets\Breakout_assets\Dreamy Blue and Violet Nebula Sky.png").convert_alpha()
Tile = pygame.image.load("C:\Coding\Assets\Breakout_assets\Minimal White Rounded Bar.png").convert_alpha()
Ball = pygame.image.load("C:\Coding\Assets\Breakout_assets\Pixelated White Pong Ball.png").convert_alpha()
Block1 = pygame.image.load("C:\Coding\Assets\Breakout_assets\Glossy Neon Green UI Button.png").convert_alpha()
Block2 = pygame.image.load("C:\Coding\Assets\Breakout_assets\Glossy Blue Game Button.png").convert_alpha()
Block3 = pygame.image.load("C:\Coding\Assets\Breakout_assets\Glossy Golden Game Button.png").convert_alpha()
font = pygame.font.Font(r"C:\Coding\Assets\Breakout_assets\NebulaBreakout.ttf", 60)
Title = font.render("Space Breakout", True, (0, 229, 255))
Start = font.render("Press space to play", True, "#66FF00EA")

# Transformation
new_background = pygame.transform.scale(Background, (1000, 500))
new_tile = pygame.transform.scale(Tile , (80, 10))
new_ball = pygame.transform.scale(Ball, (40, 40))
new_block1 = pygame.transform.scale(Block1, (60, 10))
new_block2 = pygame.transform.scale(Block2, (60, 10))
new_block3 = pygame.transform.scale(Block3, (60, 10))
new_Title = pygame.transform.scale(Title, (900, 180))
new_Start = pygame.transform.scale(Start, (900, 40))

# Ractangles
Background_rect = new_background.get_rect(center = (500, 250))
Tile_rect = new_tile.get_rect(center = (500, 450))
Ball_rect = new_ball.get_rect(center = (500, 420))
Ball_rect1 = new_ball.get_rect(center = (500, 430))
Title_rect = new_Title.get_rect(center = (500, 100))
Start_rect = new_Start.get_rect(center = (500, 230))

# Block generation  
Blocks = []
Blocks = generate_blocks()
while True:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            exit()
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE and Game == False:
                Tile_rect.center = (500, 450)
                Ball_rect.center = (500, 430)
                Game = True
                vertical = 3
                Blocks = generate_blocks()
            # if event. key == pygame.K_SPACE:
            #     for block, rect in Blocks:
            #         Screen.blit(block, rect) 
            #         if Ball_rect.colliderect(rect):
            #             vertical -= 2 * vertical
            #             entry = Blocks.index((block, rect))
            #             Blocks.pop(entry)

        if Game == True:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r:
                    horizontal = random.randint(-4, 4)
                    if horizontal == 0:
                        horizonatal = random.randint(-4, 4)
                if event.key == pygame.K_RIGHT:
                    horizontal -= 1
                if event.key == pygame.K_LEFT:
                    horizontal += 1
                if event.key == pygame.K_RETURN:
                    horizontal = 0



    if Game == True:
        key = pygame.key.get_pressed()
        if key[pygame.K_a]:
            Tile_rect.centerx -= 8
        if key[pygame.K_d]: 
           Tile_rect.centerx += 8
        # Ball physics
        Ball_rect.centerx -= horizontal
        Ball_rect.centery -= vertical
        if Ball_rect.top <= 0:
            vertical -= 2 * vertical
        if Ball_rect.left <= 0:
            horizontal -= 2 * horizontal
        if Ball_rect.right >= 1000:
            horizontal -= 2 * horizontal
        if Ball_rect.colliderect(Tile_rect):
            vertical = abs(-vertical)
            Ball_rect.bottom = Tile_rect.top
        if Tile_rect.right >= 1000:
            Tile_rect.right = 1000
        if Tile_rect.left <= 0:
            Tile_rect.left = 0

        if Ball_rect.bottom >= 500:
            Game = False
            Ball_rect.center = (500, 430)
            horizontal = random.randint(-4,4)
            vertical = 3
            Tile_rect.center = (500, 450)
            if horizontal == 0:
                horizontal = random.randint(-4, 4)
        Screen.blit(new_background, Background_rect)
        Screen.blit(new_tile, Tile_rect)
        Screen.blit(new_ball, Ball_rect)

        for block, rect in Blocks:
            Screen.blit(block, rect) 
            if Ball_rect.colliderect(rect):
                vertical = -vertical
                Blocks.remove((block, rect))
                break
        if not Blocks:
            Game = False   
    else: 
        Screen.blit(new_background, Background_rect)  
        Screen.blit(new_Title, Title_rect)
        Screen.blit(new_Start, Start_rect)
        Screen.blit(new_tile, Tile_rect)
        Screen.blit(new_ball, (Ball_rect1.x, Ball_rect1.y+10))

    pygame.display.update()
    fps.tick(90)
