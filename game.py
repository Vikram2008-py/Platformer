import pygame
from sys import exit
from random import randint

start_time = 0
def animation():
    global player_surf, index
    if player_rect.bottom < 350:
        player_surf = player_jump
    else:
        index += 0.08
        if index >= len(player):
            index = 0
        player_surf = player[int(index)]


def display_Score():
    current_time = (pygame.time.get_ticks() - start_time) //  1000
    Score_surface = Font.render(f"Score {current_time}", True, "Green")
    Score_rect = Score_surface.get_rect(topright = (1000, 0))
    Screen.blit(Score_surface, Score_rect)
    return current_time

def obstacle_movement(Obstacle_list):
    if Obstacle_list:
        for obstacle_rect in Obstacle_list:
            obstacle_rect.x -= 5

            if obstacle_rect.bottom == 350:
                Screen.blit(snail_surf, obstacle_rect)
            else:
                Screen.blit(fly_surf, obstacle_rect)

        Obstacle_list = [obstacle for obstacle in Obstacle_list if obstacle.x > -100]

        return Obstacle_list
    else:
        return []

def collisions(player ,obstacle):
    if obstacle:
        for obstacle_rect in obstacle:
            if player.colliderect(obstacle_rect):
                return False
    return True

pygame.init()
Screen = pygame.display.set_mode((1000, 500))
pygame.display.set_caption("Game")
clock = pygame.time.Clock()
Font = pygame.font.Font(None, 50)
Player_gravity = 0
score = 0

sky_surface = pygame.image.load("C:\Coding\Assets\sky-background-video-conferencing_23-2148621414.jpg").convert_alpha()
Instructions = Font.render("Instructions:", True, "Cyan")
Instructions2 = Font.render("1.The monsters come and you have to avoid them", True, "Cyan")
Instructions3 = Font.render("2.If you touch them you lose and you start again", True, "Cyan")
Instructions_rect = Instructions.get_rect(midtop = (500, 20))
ground_surface = pygame.image.load("C:\Coding\Assets\Platform.png").convert_alpha()
Title = Font.render("My game", True, "Red")
Menu = Font.render("Press SpaceButton to start", True, "Red")

# Monsters
Snail_walk_1 = pygame.image.load("C:\Coding\Assets\snail1.png").convert_alpha()
Snail_walk_2 = pygame.image.load("C:\Coding\Assets\snail2.png").convert_alpha()
snail_walk = [Snail_walk_1, Snail_walk_2]
snail_index = 0
snail_surf = snail_walk[snail_index]
Fly_image1 = pygame.image.load("C:\Coding\Assets\Fly1.png").convert_alpha()
Fly_image2 = pygame.image.load("C:\Coding\Assets\Fly2.png").convert_alpha()
Fly_image = [Fly_image1, Fly_image2]
fly_index = 0
fly_surf = Fly_image[fly_index]

# Monster Rectangle
Monster_rect_list = []

# player
player_walk1 = pygame.image.load("C:\Coding\Assets\player_walk_1.png").convert_alpha()
player_walk2 = pygame.image.load("C:\Coding\Assets\player_walk_2.png").convert_alpha()
player_jump = pygame.image.load("C:\Coding\Assets\jump.png").convert_alpha()
index = 0
player = [player_walk1, player_walk2]
player_surf = player[index]
player_rect = player_walk1.get_rect(midbottom = (50, 350))

Title_rect = Title.get_rect(center = (500, 50))
Menu_rect = Menu.get_rect(center = (500, 370))
MainPlayer = pygame.image.load("C:\Coding\Assets\player_stand.png").convert_alpha()
MainPlayer = pygame.transform.scale2x(MainPlayer)
MainPLayer_rect = MainPlayer.get_rect(center = (500,250))
Game = False

sky_surface2 = pygame.transform.scale(sky_surface, (1000, 350))
ground_surface2 = pygame.transform.scale(ground_surface, (1200, 150))

# timers
Timer = pygame.USEREVENT + 1
pygame.time.set_timer(Timer, 1500)

Snail_animation_timer= pygame.USEREVENT + 2
pygame.time.set_timer(Snail_animation_timer, 700)

FLy_animation_timer = pygame.USEREVENT + 3
pygame.time.set_timer(FLy_animation_timer, 400)

while True:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            exit()
        if Game:
            if event.type == pygame.MOUSEMOTION:
                if player_rect.collidepoint(event.pos): Player_gravity = -20
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE and player_rect.bottom >= 350: 
                    Player_gravity = -20
        else:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    Game = True
                    

                    start_time = pygame.time.get_ticks()
        if Game:
            if event.type == Timer: 
                if randint(0,2):
                    Monster_rect_list.append(Snail_walk_1.get_rect(midbottom = (1000, 350)))
                else:
                    Monster_rect_list.append(Fly_image1.get_rect(midbottom = (1000, 240)))

            if event.type == Snail_animation_timer:
                if snail_index == 0:
                    snail_index = 1
                else:
                    snail_index = 0
                snail_surf = snail_walk[snail_index]
            if event.type == FLy_animation_timer:
                if fly_index == 0:
                    fly_index = 1
                else:
                    fly_index = 0
                fly_surf = Fly_image[fly_index]
    if Game:
        animation()
        Screen.blit(sky_surface2, (0, 0))
        Screen.blit(ground_surface2, (-20,350))
        Screen.blit(Title, Title_rect)
        Player_gravity += 1
        Monster_rect_list = obstacle_movement(Monster_rect_list)
        
        player_rect.centery += Player_gravity
        if player_rect.bottom >= 350:
            player_rect.bottom = 350
            Player_gravity = 0
        
        Screen.blit(player_surf, player_rect)

        Game = collisions(player_rect, Monster_rect_list )
        score = display_Score()
    else:
        Screen.fill(("Pink"))
        if score == 0:
            Screen.blit(Menu, Menu_rect)
        else:  
            Screen.blit(score_message, score_message_rect)
        Monster_rect_list.clear()
        Screen.blit(Instructions, Instructions_rect)
        Screen.blit(Instructions2, (100, Instructions_rect.y + 50))
        Screen.blit(Instructions3, (100, Instructions_rect.y + 100))
        score_message = Font.render(f"Score: {score}", True, "Red")
        score_message_rect = score_message.get_rect(center = (500, 370))
        
        Screen.blit(MainPlayer, MainPLayer_rect )
        
        
        
        

    pygame.display.update()
    clock.tick(60)

