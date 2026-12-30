import pygame
import random
from sys import exit

# Base body
pygame.init()
Screen = pygame.display.set_mode((1000, 600))
pygame.display.set_caption("Pong")
fps = pygame.time.Clock()
font = pygame.font.Font(r"C:\Coding\Assets\NewGame\PongPixelArcade.ttf", 50)

#  Variables
horizontal_velocity = random.choice([-3, 3])
Vertical_velocity = random.choice([-5, 5])
Game = True

# Assets
Tile1 = pygame.image.load(r"C:\Coding\Assets\NewGame\Minimal White Rounded Bar.png")
Tile2 = pygame.image.load(r"C:\Coding\Assets\NewGame\Minimal White Rounded Bar.png")
Ball = pygame.image.load(r"C:\Coding\Assets\NewGame\Pixelated White Pong Ball.png")
Text_left = font.render("Game Over Left Side Wins", True, "white")
Text_right = font.render("Game Over Right Side Wins", True, "white")

# Transformation 
new_tile1 = pygame.transform.scale(Tile1, (10, 100))
new_tile2 = pygame.transform.scale(Tile2, (10, 100))
new_ball = pygame.transform.scale(Ball, (50, 50))

# Rectangles
Tile1_rect = new_tile1.get_rect(midright  = (900, 300))
Tile2_rect = new_tile2.get_rect(center  = (100, 300))
Ball_rect = new_ball.get_rect(center = (500, 300))
Text_left_rect =  Text_left.get_rect(center = (500, 300))
Text_right_rect = Text_right.get_rect(center = (500, 300))
# Main loop
while True:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            exit()
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE:
                Game = True
                Ball_rect.center = (500, 300)
                horizontal_velocity = random.choice([-3, 3])
                Vertical_velocity = random.choice([-5, 5])
        keys = pygame.key.get_pressed()
    # Movement
    if keys[pygame.K_w]:
        Tile2_rect.centery -= 5
    if keys[pygame.K_s]:
        Tile2_rect.centery += 5
    if keys[pygame.K_UP]:
        Tile1_rect.centery -= 5
    if keys[pygame.K_DOWN]:
        Tile1_rect.centery += 5

    #Main Game
    if Game:
        Screen.fill("black")
        Screen.blit(new_tile1, Tile1_rect)
        Screen.blit(new_tile2, Tile2_rect)
        Screen.blit(new_ball, Ball_rect)

        Ball_rect.centerx += horizontal_velocity
        Ball_rect.top += Vertical_velocity

        # Tile movement
        if Tile1_rect.top < 0:
            Tile1_rect.top = 0
        if Tile1_rect.bottom > 600:
            Tile1_rect.bottom = 600        
        if Tile2_rect.top < 0:
            Tile2_rect.top = 0
        if Tile2_rect.bottom > 600:
            Tile2_rect.bottom = 600

        # Ball movement  
        if Ball_rect.top == 0:
            Vertical_velocity -= Vertical_velocity * 2
        if Ball_rect.bottom == 600:
            Vertical_velocity -= Vertical_velocity * 2
        if Tile1_rect.colliderect(Ball_rect):
            horizontal_velocity -= 2 * horizontal_velocity
        if Tile2_rect.colliderect(Ball_rect):
            horizontal_velocity -= 2 * horizontal_velocity
        if Ball_rect.centerx< 0 or Ball_rect.centerx > 1000:
            Game = False

# Game over        
    else:
        Screen.fill("Black")
        if Ball_rect.centerx < 0:
            Screen.blit(Text_right , Text_right_rect)
        if Ball_rect.centerx > 1000:
            Screen.blit(Text_left, Text_left_rect)

    pygame.display.update()
    fps.tick(90)

