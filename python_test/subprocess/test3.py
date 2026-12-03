import pygame

#pygame setup
pygame.init()
screen = pygame.display.set_mode((1280, 720))
clock = pygame.time.Clock()
running = True


while running:
    for bubba in pygame.event.get():
        if bubba.type == pygame.QUIT:
            running = False

    screen.fill("green")

    pygame.display.flip()

    clock.tick(60)

pygame.quit()
