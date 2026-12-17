import pygame
import random
from pygame.locals import *

pygame.init()

clock = pygame.time.Clock()
font = pygame.font.SysFont(None, 30)

# Window settings
screen_width = 1000
screen_height = 1000

screen = pygame.display.set_mode((screen_width, screen_height))
zombie_images = [
    pygame.image.load("assets/enemies/zombie 1.png").convert_alpha(),
    pygame.image.load("assets/enemies/zombie 2.png").convert_alpha(),
    pygame.image.load("assets/enemies/zombie 3.png").convert_alpha(),
    pygame.image.load("assets/enemies/zombie 4.png").convert_alpha(),
    pygame.image.load("assets/enemies/zombie 5.png").convert_alpha()
]
pygame.display.set_caption("Roguelike")

# ----------------------------------------------------------
# Player
# ----------------------------------------------------------
player_x = 500
player_y = 500

player_size = 40
player_speed = 8

player_hp = 20
player_max_hp = 20
last_hit_time = 0
DAMAGE_COOLDOWN = 500  # milliseconds of invincibility after being hit

# ------------------------------------------------------
# XP / Level settings
# ------------------------------------------------------
player_xp = 0
player_level = 1

xp_to_next_level = 10
xp_scaling = 1.5

level_up = False  # Used later for the upgrade menu


def gain_xp(amount):
    """Give XP to the player and handle one or more level-ups."""
    global player_xp
    global player_level
    global xp_to_next_level
    global level_up

    player_xp += amount

    while player_xp >= xp_to_next_level:
        player_xp -= xp_to_next_level
        player_level += 1
        xp_to_next_level = int(xp_to_next_level * xp_scaling)
        level_up = True

        print(f"LEVEL UP! You are now level {player_level}")


# ------------------------------------------------------
# Attack settings
# ------------------------------------------------------
ATTACK_COOLDOWN = 1000  # milliseconds between attacks
ATTACK_DURATION = 1000  # how long the cone stays active
ATTACK_DAMAGE = 2
ATTACK_RANGE = 280
ATTACK_ANGLE = 90

last_attack_time = 0
attack_active = False
attack_start_time = 0
hit_this_attack = set()  # enemies already hit by the current attack

# Facing direction (starts pointing up)
facing = pygame.math.Vector2(0, -1)

# ------------------------------------------------------
# Enemies / Waves
# ------------------------------------------------------
enemies = []
wave = 1
enemies_per_wave = 5
spawn_distance = 400
enemy_size = 30
enemy_speed = 5
ENEMY_XP = 5


def spawn_wave(player_x, player_y, amount):
    new_enemies = []

    for _ in range(amount):
        # Spawn in a circle around the player
        angle = random.uniform(0, 2 * 3.14159)
        spawn_offset = pygame.math.Vector2(1, 0).rotate_rad(angle)

        x = player_x + spawn_distance * spawn_offset.x
        y = player_y + spawn_distance * spawn_offset.y

        new_enemies.append({
            "x": x,
            "y": y,
            "size": enemy_size,
            "speed": enemy_speed,
            "hp": 10,
            "xp": ENEMY_XP,
            "image": random.choice(zombie_images)
        })

    return new_enemies




def separate_enemies(enemies):
    for i, enemy1 in enumerate(enemies):
        visual_size1 = enemy1["size"] * 3
        offset1 = (visual_size1 - enemy1["size"]) / 2

        rect1 = pygame.Rect(
            enemy1["x"] - offset1,
            enemy1["y"] - offset1,
            visual_size1,
            visual_size1
        )

        for enemy2 in enemies[i + 1:]:
            visual_size2 = enemy2["size"] * 3
            offset2 = (visual_size2 - enemy2["size"]) / 2

            rect2 = pygame.Rect(
                enemy2["x"] - offset2,
                enemy2["y"] - offset2,
                visual_size2,
                visual_size2
            )

            if rect1.colliderect(rect2):
                overlap_x = min(rect1.right, rect2.right) - max(rect1.left, rect2.left)
                overlap_y = min(rect1.bottom, rect2.bottom) - max(rect1.top, rect2.top)

                if overlap_x < overlap_y:
                    push = overlap_x / 2 + 1

                    if rect1.centerx < rect2.centerx:
                        enemy1["x"] -= push
                        enemy2["x"] += push
                    else:
                        enemy1["x"] += push
                        enemy2["x"] -= push

                else:
                    push = overlap_y / 2 + 1

                    if rect1.centery < rect2.centery:
                        enemy1["y"] -= push
                        enemy2["y"] += push
                    else:
                        enemy1["y"] += push
                        enemy2["y"] -= push

                rect1.x = int(enemy1["x"] - offset1)
                rect1.y = int(enemy1["y"] - offset1)



# --------------------------------------------------------
# Check if enemies are inside the attack cone
# --------------------------------------------------------
def is_in_cone(player_center, enemy_center, facing, max_range, cone_angle):
    to_enemy = enemy_center - player_center
    distance = to_enemy.length()

    if distance > max_range or distance == 0:
        return False

    angle = facing.angle_to(to_enemy)
    return abs(angle) <= cone_angle / 2


# ------------------------------------------------------
# Draw the attack cone
# ------------------------------------------------------
def draw_cone(surface, player_center, facing, max_range, cone_angle, color):
    half = cone_angle / 2
    left = facing.rotate(-half)
    right = facing.rotate(half)

    end_left = player_center + left * max_range
    end_right = player_center + right * max_range

    pygame.draw.line(surface, color, player_center, end_left, 2)
    pygame.draw.line(surface, color, player_center, end_right, 2)


# ---------------------------------------------------------
# Game loop
# ---------------------------------------------------------
run = True

while run:
    clock.tick(60)

    # Handle events
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            run = False

    # ------------------------------------------
    # Player movement
    # ------------------------------------------
    keys = pygame.key.get_pressed()
    move = pygame.math.Vector2(0, 0)

    if keys[pygame.K_w]:
        move.y -= 1
    if keys[pygame.K_s]:
        move.y += 1
    if keys[pygame.K_a]:
        move.x -= 1
    if keys[pygame.K_d]:
        move.x += 1

    if move.length_squared() > 0:
        move = move.normalize()
        facing = move
        player_x += move.x * player_speed
        player_y += move.y * player_speed

    # Keep player inside the screen
    player_x = max(0, min(player_x, screen_width - player_size))
    player_y = max(0, min(player_y, screen_height - player_size))

    # -------------------------------------------------
    # Attack timing logic
    # -------------------------------------------------
    current_time = pygame.time.get_ticks()

    if not attack_active and current_time - last_attack_time >= ATTACK_COOLDOWN:
        attack_active = True
        attack_start_time = current_time
        hit_this_attack.clear()

    if attack_active and current_time - attack_start_time >= ATTACK_DURATION:
        attack_active = False
        last_attack_time = current_time

    # --------------------------------------------------
    # Enemy spawning and movement
    # --------------------------------------------------
    if len(enemies) == 0:
        enemies = spawn_wave(player_x, player_y, enemies_per_wave)
        enemies_per_wave += 2
        wave += 1
        print(f"Wave {wave} started!")

    for enemy in enemies:
        dx = player_x - enemy["x"]
        dy = player_y - enemy["y"]
        distance = max(1, (dx ** 2 + dy ** 2) ** 0.5)

        enemy["x"] += (dx / distance) * enemy["speed"]
        enemy["y"] += (dy / distance) * enemy["speed"]

    separate_enemies(enemies)

    # Player center (needed for the attack cone)
    player_center = pygame.math.Vector2(
        player_x + player_size / 2,
        player_y + player_size / 2
    )

    # Damage enemies inside the cone
    if attack_active:
        for i, enemy in enumerate(enemies):
            if i in hit_this_attack:
                continue

            enemy_center = pygame.math.Vector2(
                enemy["x"] + enemy["size"] / 2,
                enemy["y"] + enemy["size"] / 2
            )

            if is_in_cone(
                player_center, enemy_center, facing,
                ATTACK_RANGE, ATTACK_ANGLE
            ):
                enemy["hp"] -= ATTACK_DAMAGE
                hit_this_attack.add(i)

    # Remove dead enemies and award XP
    for enemy in enemies[:]:
        if enemy["hp"] <= 0:
            gain_xp(enemy["xp"])
            enemies.remove(enemy)

    # ---------------------------------------------------
    # Player taking damage from enemies
    # ---------------------------------------------------
    player_rect = pygame.Rect(
        player_x, player_y, player_size, player_size
    )

    for enemy in enemies:
        enemy_rect = pygame.Rect(
            enemy["x"], enemy["y"],
            enemy["size"], enemy["size"]
        )

        if player_rect.colliderect(enemy_rect):
            if current_time - last_hit_time > DAMAGE_COOLDOWN:
                player_hp -= 1
                last_hit_time = current_time
                print(f"Player Hit! HP left: {player_hp}")

                if player_hp <= 0:
                    print("You died!")
                    run = False
                break

    # ------------------------------------------
    # Drawing
    # ------------------------------------------
    screen.fill((30, 30, 30))

    # Draw the attack cone
    if attack_active:
        draw_cone(
            screen, player_center, facing,
            ATTACK_RANGE, ATTACK_ANGLE, (100, 200, 255)
        )

    # Draw player
    pygame.draw.rect(
        screen,
        (50, 150, 255),
        (player_x, player_y, player_size, player_size)
    )

    # Draw player health bar (only shows for 2 seconds after being hit)
    if current_time - last_hit_time < 2000:
        bar_width = player_size
        bar_height = 6
        bar_x = player_x
        bar_y = player_y - 12

        pygame.draw.rect(
            screen, (80, 20, 20),
            (bar_x, bar_y, bar_width, bar_height)
        )

        hp_ratio = player_hp / player_max_hp
        pygame.draw.rect(
            screen, (0, 220, 80),
            (bar_x, bar_y, bar_width * hp_ratio, bar_height)
        )

    # Draw enemies
   
    # Draw enemies
    for enemy in enemies:
        visual_size = enemy["size"] * 3

        enemy_image = pygame.transform.scale(
            enemy["image"],
            (visual_size, visual_size)
        )

        # Center the larger image over the original hitbox
        draw_x = enemy["x"] - (visual_size - enemy["size"]) / 2
        draw_y = enemy["y"] - (visual_size - enemy["size"]) / 2

        screen.blit(
            enemy_image,
            (draw_x, draw_y)
        )


    # Center the larger image over the original hitbox
    draw_x = enemy["x"] - (visual_size - enemy["size"]) / 2
    draw_y = enemy["y"] - (visual_size - enemy["size"]) / 2

    screen.blit(
        enemy_image,
        (draw_x, draw_y)
    )

    # ------------------------------------------------------
    # Draw XP bar and level information
    # ------------------------------------------------------
    bar_width = 400
    bar_height = 15
    bar_x = (screen_width - bar_width) // 2
    bar_y = screen_height - 40

    # XP bar background
    pygame.draw.rect(
        screen,
        (60, 60, 60),
        (bar_x, bar_y, bar_width, bar_height)
    )

    # Current XP progress
    xp_ratio = player_xp / xp_to_next_level
    pygame.draw.rect(
        screen,
        (180, 80, 255),
        (bar_x, bar_y, int(bar_width * xp_ratio), bar_height)
    )

    # XP bar border
    pygame.draw.rect(
        screen,
        (255, 255, 255),
        (bar_x, bar_y, bar_width, bar_height),
        2
    )

    # Level text
    level_text = font.render(
        f"LEVEL {player_level}", True, (255, 255, 255)
    )
    screen.blit(level_text, (bar_x, bar_y - 30))

    # XP text
    xp_text = font.render(
        f"{player_xp} / {xp_to_next_level} XP",
        True,
        (255, 255, 255)
    )
    screen.blit(xp_text, (bar_x + bar_width + 15, bar_y - 2))

    pygame.display.update()

pygame.quit()
