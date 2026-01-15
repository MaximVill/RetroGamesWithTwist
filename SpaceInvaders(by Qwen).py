import pygame
import sys
import random
import math

# Initialize pygame
pygame.init()

# Constants
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60

# Colors (retro palette)
BACKGROUND = (10, 10, 30)
PLAYER_COLOR = (0, 255, 100)  # Bright green
ENEMY_COLORS = [(255, 100, 100), (255, 150, 100), (255, 200, 100)]  # Red-orange gradient
BULLET_COLOR = (255, 255, 200)  # White-yellow
SHIELD_COLOR = (100, 200, 255)  # Blue
TEXT_COLOR = (0, 200, 255)  # Cyan
WALL_COLOR = (200, 200, 50)  # Yellow


class Player:
    def __init__(self):
        self.width = 40
        self.height = 20
        self.x = SCREEN_WIDTH // 2 - self.width // 2
        self.y = SCREEN_HEIGHT - 50
        self.speed = 5
        self.can_shoot = True
        self.shoot_cooldown = 0
        self.lives = 3

    def update(self, keys):
        # Movement
        if keys[pygame.K_LEFT] and self.x > 0:
            self.x -= self.speed
        if keys[pygame.K_RIGHT] and self.x < SCREEN_WIDTH - self.width:
            self.x += self.speed

        # Shooting cooldown
        if self.shoot_cooldown > 0:
            self.shoot_cooldown -= 1
            self.can_shoot = False
        else:
            self.can_shoot = True

    def shoot(self):
        if self.can_shoot:
            self.shoot_cooldown = 15  # 15 frames cooldown
            return Bullet(self.x + self.width // 2 - 2, self.y, -8, True)
        return None

    def draw(self, surface):
        # Draw ship as a simple triangle pointing up
        points = [
            (self.x + self.width // 2, self.y),
            (self.x, self.y + self.height),
            (self.x + self.width, self.y + self.height)
        ]
        pygame.draw.polygon(surface, PLAYER_COLOR, points)
        # Draw cockpit
        pygame.draw.circle(surface, (200, 255, 255),
                           (self.x + self.width // 2, self.y + 8), 4)


class Enemy:
    def __init__(self, x, y, enemy_type=0):
        self.x = x
        self.y = y
        self.width = 35
        self.height = 30
        self.type = enemy_type  # 0: bottom row, 1: middle, 2: top
        self.points = [10, 20, 30][enemy_type]
        self.can_shoot = True
        self.shoot_timer = random.randint(60, 180)  # Random shooting timer

    def update(self, delta_x, delta_y):
        self.x += delta_x
        self.y += delta_y

        # Update shooting timer
        if self.can_shoot:
            self.shoot_timer -= 1
            if self.shoot_timer <= 0:
                self.shoot_timer = random.randint(90, 240)
                return True
        return False

    def draw(self, surface):
        color = ENEMY_COLORS[self.type]
        # Draw enemy as a simple octopus-like shape
        pygame.draw.rect(surface, color, (self.x, self.y, self.width, self.height // 2))
        # Draw tentacles
        for i in range(4):
            leg_x = self.x + i * (self.width // 3)
            pygame.draw.line(surface, color, (leg_x, self.y + self.height // 2),
                             (leg_x + 2, self.y + self.height), 2)
        # Draw eyes
        eye_size = 3
        pygame.draw.circle(surface, BACKGROUND, (self.x + self.width // 3, self.y + 8), eye_size)
        pygame.draw.circle(surface, BACKGROUND, (self.x + 2 * self.width // 3, self.y + 8), eye_size)


class Bullet:
    def __init__(self, x, y, speed, is_player):
        self.x = x
        self.y = y
        self.speed = speed
        self.is_player = is_player
        self.width = 4
        self.height = 8
        self.active = True

    def update(self):
        self.y += self.speed
        # Deactivate if out of bounds
        if self.y < 0 or self.y > SCREEN_HEIGHT:
            self.active = False

    def draw(self, surface):
        color = BULLET_COLOR if self.is_player else (255, 100, 100)
        pygame.draw.rect(surface, color, (self.x, self.y, self.width, self.height))


class Shield:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.width = 80
        self.height = 40
        self.max_health = 8
        self.health = self.max_health
        self.pixels = []  # Store damaged pixels for visual effect
        self.generate_pixels()

    def generate_pixels(self):
        self.pixels = []
        for i in range(0, self.width, 4):
            for j in range(0, self.height, 4):
                if random.random() > 0.3:  # Some gaps for retro look
                    self.pixels.append([i, j, True])  # [x, y, intact]

    def take_damage(self, bullet_x, bullet_y):
        if self.health <= 0:
            return

        # Find pixels near the bullet impact
        damage_radius = 12
        for pixel in self.pixels:
            if pixel[2]:  # If intact
                px, py = self.x + pixel[0], self.y + pixel[1]
                distance = math.sqrt((px - bullet_x) ** 2 + (py - bullet_y) ** 2)
                if distance < damage_radius:
                    pixel[2] = False  # Mark as damaged
                    self.health -= 0.2
                    if self.health <= 0:
                        break

    def draw(self, surface):
        if self.health <= 0:
            return

        for pixel in self.pixels:
            if pixel[2]:  # Only draw intact pixels
                pygame.draw.rect(surface, SHIELD_COLOR,
                                 (self.x + pixel[0], self.y + pixel[1], 3, 3))


class GravityWell:
    """The unique twist: Dynamic gravity wells that bend bullet trajectories"""

    def __init__(self, x, y, strength=0.8, radius=80):
        self.x = x
        self.y = y
        self.strength = strength
        self.radius = radius
        self.active = True
        self.pulse_timer = 0

    def update(self):
        self.pulse_timer = (self.pulse_timer + 0.1) % (2 * math.pi)

    def affect_bullet(self, bullet):
        if not self.active:
            return

        # Calculate distance from bullet to gravity well
        dx = self.x - bullet.x
        dy = self.y - bullet.y
        distance = math.sqrt(dx * dx + dy * dy)

        if distance < self.radius and distance > 0:
            # Calculate gravitational pull
            force = self.strength * (1 - distance / self.radius)
            # Normalize direction
            dx_norm = dx / distance
            dy_norm = dy / distance
            # Apply force to bullet velocity
            if bullet.is_player:
                # Player bullets are attracted to the well
                bullet.speed += dy_norm * force * 0.3
                # Add horizontal component for curved trajectory
                bullet.x += dx_norm * force * 0.5
            else:
                # Enemy bullets are repelled by the well
                bullet.speed += dy_norm * force * -0.2
                bullet.x -= dx_norm * force * 0.3

    def draw(self, surface):
        if not self.active:
            return

        # Pulsing effect
        pulse = abs(math.sin(self.pulse_timer)) * 0.5 + 0.5
        alpha = int(100 * pulse)
        size = int(self.radius * 0.3 * pulse)

        # Draw gravity well visualization
        pygame.draw.circle(surface, (100, 100, 255, alpha), (int(self.x), int(self.y)), size)
        pygame.draw.circle(surface, (150, 150, 255, alpha // 2), (int(self.x), int(self.y)), int(self.radius * 0.7), 1)


class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Space Invaders: Gravity Wells")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont('monospace', 24)
        self.small_font = pygame.font.SysFont('monospace', 16)

        self.reset_game()

    def reset_game(self):
        self.player = Player()
        self.bullets = []
        self.enemies = []
        self.shields = []
        self.gravity_wells = []
        self.score = 0
        self.wave = 1
        self.enemy_direction = 1  # 1 for right, -1 for left
        self.enemy_speed = 1.0
        self.enemy_drop_speed = 20
        self.enemy_move_timer = 0
        self.enemy_move_interval = 30  # Frames between enemy moves
        self.game_over = False
        self.wave_complete = False

        self.create_enemies()
        self.create_shields()
        self.create_gravity_wells()

    def create_enemies(self):
        self.enemies = []
        rows = 5
        cols = 10
        start_x = (SCREEN_WIDTH - cols * 40) // 2
        start_y = 80

        for row in range(rows):
            for col in range(cols):
                enemy_type = min(row // 2, 2)  # Group rows into types
                x = start_x + col * 40
                y = start_y + row * 35
                self.enemies.append(Enemy(x, y, enemy_type))

    def create_shields(self):
        self.shields = []
        num_shields = 4
        shield_spacing = SCREEN_WIDTH // (num_shields + 1)
        for i in range(num_shields):
            x = shield_spacing * (i + 1) - 40
            self.shields.append(Shield(x, SCREEN_HEIGHT - 150))

    def create_gravity_wells(self):
        """Create gravity wells based on current wave"""
        self.gravity_wells = []
        num_wells = min(self.wave, 3)  # Increase wells with waves

        # Place wells in strategic positions
        positions = [
            (SCREEN_WIDTH // 4, SCREEN_HEIGHT // 3),
            (3 * SCREEN_WIDTH // 4, SCREEN_HEIGHT // 3),
            (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
        ]

        for i in range(num_wells):
            x, y = positions[i]
            strength = 0.6 + self.wave * 0.1  # Stronger wells in later waves
            radius = 70 + self.wave * 10
            self.gravity_wells.append(GravityWell(x, y, strength, radius))

    def handle_input(self):
        keys = pygame.key.get_pressed()
        self.player.update(keys)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    bullet = self.player.shoot()
                    if bullet:
                        self.bullets.append(bullet)
                elif event.key == pygame.K_r and self.game_over:
                    self.reset_game()
                elif event.key == pygame.K_ESCAPE:
                    return False
        return True

    def update(self):
        if self.game_over:
            return

        # Update player bullets
        for bullet in self.bullets[:]:
            bullet.update()
            if not bullet.active:
                self.bullets.remove(bullet)

        # Update gravity wells
        for well in self.gravity_wells:
            well.update()
            # Apply gravity effects to all bullets
            for bullet in self.bullets:
                well.affect_bullet(bullet)

        # Update enemies
        self.enemy_move_timer += 1
        if self.enemy_move_timer >= self.enemy_move_interval:
            self.enemy_move_timer = 0
            self.move_enemies()

        # Enemy shooting
        for enemy in self.enemies[:]:
            if enemy.update(0, 0):  # Check if should shoot
                # Find lowest enemy in same column to prevent over-shooting
                can_shoot = True
                for other_enemy in self.enemies:
                    if (other_enemy.x == enemy.x and
                            other_enemy.y > enemy.y and
                            other_enemy.y - enemy.y < 50):
                        can_shoot = False
                        break

                if can_shoot:
                    self.bullets.append(Bullet(enemy.x + enemy.width // 2,
                                               enemy.y + enemy.height, 4, False))

        # Collision detection
        self.check_collisions()

        # Check wave completion
        if len(self.enemies) == 0:
            self.wave_complete = True
            self.wave += 1
            self.enemy_speed *= 1.2
            self.enemy_move_interval = max(10, self.enemy_move_interval - 2)
            self.create_enemies()
            self.create_gravity_wells()
            self.wave_complete = False

        # Check game over conditions
        if self.player.lives <= 0:
            self.game_over = True

        # Check if enemies reached bottom
        for enemy in self.enemies:
            if enemy.y + enemy.height >= self.player.y:
                self.game_over = True
                break

    def move_enemies(self):
        # Check if enemies need to change direction or descend
        move_down = False
        new_direction = self.enemy_direction

        for enemy in self.enemies:
            next_x = enemy.x + self.enemy_direction * self.enemy_speed
            if (next_x <= 20 or next_x >= SCREEN_WIDTH - enemy.width - 20):
                move_down = True
                new_direction = -self.enemy_direction
                break

        # Move enemies
        delta_x = new_direction * self.enemy_speed if not move_down else 0
        delta_y = self.enemy_drop_speed if move_down else 0
        self.enemy_direction = new_direction if move_down else self.enemy_direction

        for enemy in self.enemies:
            enemy.x += delta_x
            enemy.y += delta_y

    def check_collisions(self):
        for bullet in self.bullets[:]:
            if not bullet.active:
                continue

            # Player bullet vs enemy
            if bullet.is_player:
                for enemy in self.enemies[:]:
                    if (bullet.x < enemy.x + enemy.width and
                            bullet.x + bullet.width > enemy.x and
                            bullet.y < enemy.y + enemy.height and
                            bullet.y + bullet.height > enemy.y):
                        # Hit!
                        self.score += enemy.points
                        self.enemies.remove(enemy)
                        bullet.active = False
                        if bullet in self.bullets:
                            self.bullets.remove(bullet)
                        break

            # Enemy bullet vs player
            else:
                if (bullet.x < self.player.x + self.player.width and
                        bullet.x + bullet.width > self.player.x and
                        bullet.y < self.player.y + self.player.height and
                        bullet.y + bullet.height > self.player.y):
                    # Player hit!
                    self.player.lives -= 1
                    bullet.active = False
                    if bullet in self.bullets:
                        self.bullets.remove(bullet)

            # Bullet vs shields
            for shield in self.shields[:]:
                if (shield.health > 0 and
                        bullet.x < shield.x + shield.width and
                        bullet.x + bullet.width > shield.x and
                        bullet.y < shield.y + shield.height and
                        bullet.y + bullet.height > shield.y):
                    shield.take_damage(bullet.x + bullet.width // 2,
                                       bullet.y + bullet.height // 2)
                    bullet.active = False
                    if bullet in self.bullets:
                        self.bullets.remove(bullet)
                    break

    def draw(self):
        self.screen.fill(BACKGROUND)

        # Draw stars background
        for i in range(50):
            x = (i * 17) % SCREEN_WIDTH
            y = (i * 13) % SCREEN_HEIGHT
            raw_brightness = 100 + 155 * math.sin(pygame.time.get_ticks() * 0.001 + i)
            brightness = max(0, min(255, int(raw_brightness)))
            pygame.draw.circle(self.screen, (brightness, brightness, brightness), (x, y), 1)

        # Draw gravity wells first (background effect)
        for well in self.gravity_wells:
            well.draw(self.screen)

        # Draw game objects
        self.player.draw(self.screen)

        for enemy in self.enemies:
            enemy.draw(self.screen)

        for bullet in self.bullets:
            bullet.draw(self.screen)

        for shield in self.shields:
            shield.draw(self.screen)

        # Draw UI
        score_text = self.font.render(f"Score: {self.score}", True, TEXT_COLOR)
        lives_text = self.font.render(f"Lives: {self.player.lives}", True, TEXT_COLOR)
        wave_text = self.font.render(f"Wave: {self.wave}", True, TEXT_COLOR)

        self.screen.blit(score_text, (10, 10))
        self.screen.blit(lives_text, (10, 40))
        self.screen.blit(wave_text, (10, 70))

        # Draw instructions
        instr = self.small_font.render("Arrow Keys: Move | SPACE: Shoot", True, TEXT_COLOR)
        self.screen.blit(instr, (SCREEN_WIDTH - instr.get_width() - 10, 10))

        # Draw gravity well info
        gravity_info = self.small_font.render("Gravity Wells bend bullet trajectories!", True, (150, 150, 255))
        self.screen.blit(gravity_info, (SCREEN_WIDTH // 2 - gravity_info.get_width() // 2, SCREEN_HEIGHT - 25))

        # Draw game over screen
        if self.game_over:
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 180))
            self.screen.blit(overlay, (0, 0))

            game_over_text = self.font.render("GAME OVER", True, (255, 100, 100))
            final_score = self.font.render(f"Final Score: {self.score}", True, TEXT_COLOR)
            restart_text = self.small_font.render("Press R to Restart, ESC to Quit", True, TEXT_COLOR)

            self.screen.blit(game_over_text,
                             (SCREEN_WIDTH // 2 - game_over_text.get_width() // 2, SCREEN_HEIGHT // 2 - 50))
            self.screen.blit(final_score, (SCREEN_WIDTH // 2 - final_score.get_width() // 2, SCREEN_HEIGHT // 2))
            self.screen.blit(restart_text, (SCREEN_WIDTH // 2 - restart_text.get_width() // 2, SCREEN_HEIGHT // 2 + 50))

        pygame.display.flip()

    def run(self):
        running = True
        while running:
            running = self.handle_input()
            self.update()
            self.draw()
            self.clock.tick(FPS)

        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    game = Game()
    game.run()