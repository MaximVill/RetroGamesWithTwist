import pygame
import random
import math
from enum import Enum

# Initialize pygame
pygame.init()
pygame.display.set_caption("GRAVITY INVADERS - Retro Arcade with a Twist")

# Constants
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GREEN = (0, 255, 0)
RED = (255, 50, 50)
YELLOW = (255, 255, 0)
CYAN = (0, 255, 255)
PURPLE = (180, 0, 255)
ORANGE = (255, 165, 0)


class GravityWellState(Enum):
    INACTIVE = 0
    CHARGING = 1
    ACTIVE = 2
    COOLDOWN = 3


class GravityWell:
    """ORIGINAL TWIST: Gravity Wells that alter projectile physics"""

    def __init__(self):
        self.state = GravityWellState.INACTIVE
        self.position = (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
        self.radius = 0
        self.max_radius = 150
        self.strength = 0
        self.timer = 0
        self.charge_time = 120  # 2 seconds at 60 FPS
        self.active_time = 180  # 3 seconds
        self.cooldown_time = 300  # 5 seconds
        self.pull_strength = 0.5
        self.projectile_count = 0

    def activate(self, player_x):
        if self.state == GravityWellState.INACTIVE:
            self.state = GravityWellState.CHARGING
            self.position = (player_x, SCREEN_HEIGHT // 2)
            self.radius = 0
            self.strength = 0
            self.timer = 0
            self.projectile_count = 0

    def update(self):
        if self.state == GravityWellState.INACTIVE:
            return

        self.timer += 1

        if self.state == GravityWellState.CHARGING:
            self.radius = (self.timer / self.charge_time) * 50
            self.strength = (self.timer / self.charge_time)

            if self.timer >= self.charge_time:
                self.state = GravityWellState.ACTIVE
                self.timer = 0
                self.radius = self.max_radius

        elif self.state == GravityWellState.ACTIVE:
            self.strength = 1.0 - (self.timer / self.active_time) * 0.5

            if self.timer >= self.active_time:
                self.state = GravityWellState.COOLDOWN
                self.timer = 0

        elif self.state == GravityWellState.COOLDOWN:
            if self.timer >= self.cooldown_time:
                self.state = GravityWellState.INACTIVE

    def affect_projectile(self, projectile_pos, projectile_vel):
        """Apply gravitational pull to projectiles"""
        if self.state != GravityWellState.ACTIVE:
            return projectile_vel

        dx = self.position[0] - projectile_pos[0]
        dy = self.position[1] - projectile_pos[1]
        distance_sq = dx * dx + dy * dy

        if distance_sq < self.radius ** 2:
            distance = math.sqrt(distance_sq)
            if distance > 0:
                # Inverse square law for gravity
                force = (self.radius - distance) / self.radius
                force = max(0, force * self.strength * self.pull_strength)

                # Normalize direction vector
                dx /= distance
                dy /= distance

                # Apply gravitational pull
                new_vx = projectile_vel[0] + dx * force * 2
                new_vy = projectile_vel[1] + dy * force * 2
                return (new_vx, new_vy)

        return projectile_vel

    def is_point_in_well(self, point):
        if self.state != GravityWellState.ACTIVE:
            return False

        dx = point[0] - self.position[0]
        dy = point[1] - self.position[1]
        return dx * dx + dy * dy < self.radius ** 2

    def draw(self, screen):
        if self.state == GravityWellState.INACTIVE:
            return

        x, y = self.position

        if self.state == GravityWellState.CHARGING:
            # Pulsing charging effect
            pulse = math.sin(pygame.time.get_ticks() * 0.01) * 5 + 10
            color_alpha = int(self.strength * 200)

            # Draw multiple concentric circles
            for i in range(3):
                radius = self.radius - i * pulse
                if radius > 0:
                    surface = pygame.Surface((int(radius * 2), int(radius * 2)), pygame.SRCALPHA)
                    alpha = color_alpha // (i + 2)
                    pygame.draw.circle(surface, (0, 200, 255, alpha),
                                       (int(radius), int(radius)), int(radius), 2)
                    screen.blit(surface, (x - radius, y - radius))

        elif self.state == GravityWellState.ACTIVE:
            # Active gravity well with strong visual effect
            pulse = math.sin(pygame.time.get_ticks() * 0.02) * 10

            # Main well
            surface = pygame.Surface((int(self.radius * 2), int(self.radius * 2)), pygame.SRCALPHA)
            pygame.draw.circle(surface, (0, 150, 255, 100),
                               (int(self.radius), int(self.radius)), int(self.radius))
            screen.blit(surface, (x - self.radius, y - self.radius))

            # Pulsing border
            border_radius = self.radius + pulse
            pygame.draw.circle(screen, CYAN, (x, y), int(border_radius), 3)

            # Spiral effect
            for angle in range(0, 360, 45):
                rad_angle = math.radians(angle + pygame.time.get_ticks() * 0.01)
                spiral_radius = 20 + pulse
                spiral_x = x + math.cos(rad_angle) * (self.radius - 30)
                spiral_y = y + math.sin(rad_angle) * (self.radius - 30)
                pygame.draw.circle(screen, WHITE, (int(spiral_x), int(spiral_y)), 3)

            # Draw projectile count
            if self.projectile_count > 0:
                font = pygame.font.Font(None, 36)
                count_text = font.render(str(self.projectile_count), True, YELLOW)
                screen.blit(count_text, (x - 10, y - 50))

        elif self.state == GravityWellState.COOLDOWN:
            # Fading cooldown indicator
            alpha = int((1 - self.timer / self.cooldown_time) * 100)
            if alpha > 0:
                surface = pygame.Surface((30, 30), pygame.SRCALPHA)
                pygame.draw.circle(surface, (100, 100, 100, alpha), (15, 15), 15)
                screen.blit(surface, (x - 15, y - 15))


class Player:
    def __init__(self):
        self.width = 50
        self.height = 30
        self.x = SCREEN_WIDTH // 2
        self.y = SCREEN_HEIGHT - 60
        self.speed = 6
        self.lives = 3
        self.score = 0
        self.shoot_cooldown = 0
        self.shoot_delay = 20
        self.gravity_well_cooldown = 0
        self.gravity_well_delay = 600  # 10 seconds
        self.invulnerable = 0
        self.invulnerable_time = 60

    def update(self, keys):
        # Movement
        if keys[pygame.K_LEFT] and self.x > self.width // 2:
            self.x -= self.speed
        if keys[pygame.K_RIGHT] and self.x < SCREEN_WIDTH - self.width // 2:
            self.x += self.speed

        # Shooting
        if self.shoot_cooldown > 0:
            self.shoot_cooldown -= 1

        if keys[pygame.K_SPACE] and self.shoot_cooldown == 0:
            self.shoot_cooldown = self.shoot_delay
            return True

        # Gravity well activation
        if self.gravity_well_cooldown > 0:
            self.gravity_well_cooldown -= 1

        if keys[pygame.K_g] and self.gravity_well_cooldown == 0:
            self.gravity_well_cooldown = self.gravity_well_delay
            return "gravity_well"

        # Invulnerability timer
        if self.invulnerable > 0:
            self.invulnerable -= 1

        return False

    def take_damage(self):
        if self.invulnerable == 0:
            self.lives -= 1
            self.invulnerable = self.invulnerable_time
            return True
        return False

    def get_rect(self):
        return pygame.Rect(self.x - self.width // 2, self.y - self.height // 2,
                           self.width, self.height)

    def draw(self, screen):
        # Draw ship with flashing effect if invulnerable
        if self.invulnerable > 0 and self.invulnerable % 10 < 5:
            return

        # Main ship body
        points = [
            (self.x, self.y - self.height // 2),  # Nose
            (self.x - self.width // 2, self.y + self.height // 2),  # Left wing
            (self.x + self.width // 2, self.y + self.height // 2),  # Right wing
        ]
        pygame.draw.polygon(screen, GREEN, points)

        # Cockpit
        pygame.draw.circle(screen, CYAN, (self.x, self.y - 5), 8)

        # Engine glow
        if pygame.time.get_ticks() % 200 < 100:
            engine_points = [
                (self.x - 10, self.y + self.height // 2),
                (self.x, self.y + self.height // 2 + 15),
                (self.x + 10, self.y + self.height // 2),
            ]
            pygame.draw.polygon(screen, YELLOW, engine_points)

        # Draw gravity well cooldown indicator
        if self.gravity_well_cooldown > 0:
            progress = 1 - (self.gravity_well_cooldown / self.gravity_well_delay)
            bar_width = 40
            bar_height = 5
            fill_width = int(bar_width * progress)
            pygame.draw.rect(screen, (100, 100, 100),
                             (self.x - bar_width // 2, self.y + 40, bar_width, bar_height))
            pygame.draw.rect(screen, CYAN,
                             (self.x - bar_width // 2, self.y + 40, fill_width, bar_height))


class AlienType(Enum):
    SQUID = 0
    CRAB = 1
    OCTOPUS = 2


class Alien:
    def __init__(self, x, y, alien_type, wave):
        self.type = alien_type
        self.width = 40
        self.height = 30
        self.x = x
        self.y = y
        self.speed = 1 + wave * 0.2
        self.direction = 1
        self.move_timer = 0
        self.move_delay = 60 - wave * 5  # Gets faster each wave
        self.animation_frame = 0
        self.shoot_chance = 0.001 + wave * 0.0005
        self.alive = True

        # Type-specific properties
        if self.type == AlienType.SQUID:
            self.color = CYAN
            self.points = 30
            self.shoot_chance *= 1.5
        elif self.type == AlienType.CRAB:
            self.color = YELLOW
            self.points = 20
            self.width = 45
        else:  # OCTOPUS
            self.color = RED
            self.points = 10
            self.width = 50
            self.height = 35

    def update(self, move_down=False):
        self.move_timer += 1

        if move_down:
            self.y += self.height // 2
            self.direction *= -1
            self.move_timer = 0
        elif self.move_timer >= self.move_delay:
            self.x += self.speed * self.direction
            self.move_timer = 0
            self.animation_frame = 1 - self.animation_frame

        # Random shooting
        if random.random() < self.shoot_chance:
            return True
        return False

    def get_rect(self):
        return pygame.Rect(self.x - self.width // 2, self.y - self.height // 2,
                           self.width, self.height)

    def draw(self, screen):
        if not self.alive:
            return

        # Draw alien body
        if self.type == AlienType.SQUID:
            # Squid shape
            body_rect = pygame.Rect(self.x - self.width // 2, self.y - self.height // 3,
                                    self.width, self.height * 2 // 3)
            pygame.draw.ellipse(screen, self.color, body_rect)

            # Tentacles
            tent_y = self.y + self.height // 3
            for i in range(3):
                tent_x = self.x - self.width // 3 + i * self.width // 3
                tent_height = 10 + self.animation_frame * 5
                pygame.draw.line(screen, self.color,
                                 (tent_x, tent_y),
                                 (tent_x, tent_y + tent_height), 3)

        elif self.type == AlienType.CRAB:
            # Crab shape
            body_rect = pygame.Rect(self.x - self.width // 2, self.y - self.height // 2,
                                    self.width, self.height)
            pygame.draw.ellipse(screen, self.color, body_rect)

            # Claws
            claw_length = 15 + self.animation_frame * 5
            pygame.draw.line(screen, self.color,
                             (self.x - self.width // 2, self.y),
                             (self.x - self.width // 2 - claw_length, self.y), 4)
            pygame.draw.line(screen, self.color,
                             (self.x + self.width // 2, self.y),
                             (self.x + self.width // 2 + claw_length, self.y), 4)

        else:  # OCTOPUS
            # Octopus shape
            center_radius = self.width // 3
            pygame.draw.circle(screen, self.color, (self.x, self.y), center_radius)

            # Arms
            for angle in range(0, 360, 45):
                rad_angle = math.radians(angle)
                arm_length = 20 + self.animation_frame * 5
                end_x = self.x + math.cos(rad_angle) * (center_radius + arm_length)
                end_y = self.y + math.sin(rad_angle) * (center_radius + arm_length)
                pygame.draw.line(screen, self.color,
                                 (self.x, self.y),
                                 (end_x, end_y), 4)

        # Draw eyes
        eye_offset = 5 if self.animation_frame == 0 else 8
        pygame.draw.circle(screen, WHITE, (self.x - eye_offset, self.y - 5), 3)
        pygame.draw.circle(screen, WHITE, (self.x + eye_offset, self.y - 5), 3)
        pygame.draw.circle(screen, BLACK, (self.x - eye_offset, self.y - 5), 1)
        pygame.draw.circle(screen, BLACK, (self.x + eye_offset, self.y - 5), 1)


class Projectile:
    def __init__(self, x, y, velocity, is_player=True):
        self.x = x
        self.y = y
        self.vx, self.vy = velocity
        self.radius = 4 if is_player else 3
        self.color = GREEN if is_player else RED
        self.is_player = is_player
        self.active = True

    def update(self, gravity_well):
        if not self.active:
            return False

        # Apply gravity well effects
        if gravity_well:
            new_vel = gravity_well.affect_projectile((self.x, self.y), (self.vx, self.vy))
            self.vx, self.vy = new_vel

        self.x += self.vx
        self.y += self.vy

        # Check boundaries
        if (self.x < 0 or self.x > SCREEN_WIDTH or
                self.y < 0 or self.y > SCREEN_HEIGHT):
            self.active = False
            return False

        return True

    def get_rect(self):
        return pygame.Rect(self.x - self.radius, self.y - self.radius,
                           self.radius * 2, self.radius * 2)

    def draw(self, screen):
        if not self.active:
            return

        # Draw projectile with trail
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), self.radius)

        # Trail effect
        trail_length = 8
        for i in range(1, 4):
            alpha = 255 - i * 80
            trail_x = self.x - self.vx * i * 0.5
            trail_y = self.y - self.vy * i * 0.5
            trail_radius = self.radius - i
            if trail_radius > 0:
                surface = pygame.Surface((trail_radius * 2, trail_radius * 2), pygame.SRCALPHA)
                pygame.draw.circle(surface, (*self.color, alpha),
                                   (trail_radius, trail_radius), trail_radius)
                screen.blit(surface, (trail_x - trail_radius, trail_y - trail_radius))


class Shield:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.width = 80
        self.height = 40
        self.health = 4
        self.cells = []
        self.create_cells()

    def create_cells(self):
        cell_size = 8
        for row in range(5):
            for col in range(10):
                if (row == 0 and col in [4, 5] or
                        row == 4 and col in [0, 9] or
                        col == 0 and row in [0, 4] or
                        col == 9 and row in [0, 4]):
                    continue
                cell_x = self.x - self.width // 2 + col * cell_size
                cell_y = self.y - self.height // 2 + row * cell_size
                self.cells.append((cell_x, cell_y))

    def check_collision(self, projectile_rect):
        for cell in self.cells[:]:  # Iterate over copy for safe removal
            cell_rect = pygame.Rect(cell[0], cell[1], 8, 8)
            if cell_rect.colliderect(projectile_rect):
                self.cells.remove(cell)

                # Create destruction effect
                for _ in range(5):
                    particle_x = cell[0] + 4
                    particle_y = cell[1] + 4
                    particle_vx = random.uniform(-2, 2)
                    particle_vy = random.uniform(-2, 2)
                    # Particles would be added to a particle system in a full implementation

                return True
        return False

    def draw(self, screen):
        for cell in self.cells:
            cell_rect = pygame.Rect(cell[0], cell[1], 8, 8)
            health_color = (0, 200, 0) if self.health > 2 else (200, 200, 0)
            pygame.draw.rect(screen, health_color, cell_rect)


class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 36)
        self.small_font = pygame.font.Font(None, 24)
        self.reset_game()

    def reset_game(self):
        self.player = Player()
        self.gravity_well = GravityWell()
        self.aliens = []
        self.projectiles = []
        self.shields = []
        self.wave = 1
        self.game_over = False
        self.wave_complete = False
        self.wave_timer = 0
        self.create_aliens()
        self.create_shields()

    def create_aliens(self):
        self.aliens.clear()
        rows = 3 + min(self.wave // 3, 3)  # Max 6 rows
        cols = 8 + min(self.wave // 2, 4)  # Max 12 columns

        start_x = 100
        start_y = 80
        spacing_x = 60
        spacing_y = 50

        for row in range(rows):
            for col in range(cols):
                x = start_x + col * spacing_x
                y = start_y + row * spacing_y

                # Assign types based on row
                if row == 0:
                    alien_type = AlienType.SQUID
                elif row < rows // 2:
                    alien_type = AlienType.CRAB
                else:
                    alien_type = AlienType.OCTOPUS

                self.aliens.append(Alien(x, y, alien_type, self.wave))

    def create_shields(self):
        self.shields.clear()
        for i in range(4):
            x = 200 + i * 150
            y = SCREEN_HEIGHT - 150
            self.shields.append(Shield(x, y))

    def update(self, keys):
        if self.game_over:
            return

        # Handle wave transition
        if self.wave_complete:
            self.wave_timer += 1
            if self.wave_timer > 180:  # 3 second delay
                self.wave += 1
                self.create_aliens()
                self.wave_complete = False
                self.wave_timer = 0
            return

        # Update player
        player_action = self.player.update(keys)

        if player_action == True:
            # Create player projectile
            self.projectiles.append(Projectile(
                self.player.x, self.player.y - 20,
                (0, -8), True
            ))
        elif player_action == "gravity_well":
            self.gravity_well.activate(self.player.x)

        # Update gravity well
        self.gravity_well.update()

        # Update aliens and check if they should move down
        move_down = False
        rightmost = max(alien.x for alien in self.aliens if alien.alive) if self.aliens else 0
        leftmost = min(alien.x for alien in self.aliens if alien.alive) if self.aliens else 0

        if rightmost > SCREEN_WIDTH - 80 or leftmost < 80:
            move_down = True

        # Update each alien
        for alien in self.aliens:
            if alien.alive:
                if alien.update(move_down):
                    # Alien shoots
                    self.projectiles.append(Projectile(
                        alien.x, alien.y + 20,
                        (random.uniform(-1, 1), 4), False
                    ))

                # Check if alien reached bottom
                if alien.y > SCREEN_HEIGHT - 100:
                    self.game_over = True

        # Update projectiles
        projectile_count_in_well = 0
        for projectile in self.projectiles[:]:
            if not projectile.update(self.gravity_well):
                self.projectiles.remove(projectile)
                continue

            # Count projectiles in gravity well
            if self.gravity_well.is_point_in_well((projectile.x, projectile.y)):
                projectile_count_in_well += 1

            # Check collisions
            projectile_rect = projectile.get_rect()

            if projectile.is_player:
                # Player projectile hits alien
                for alien in self.aliens:
                    if alien.alive and alien.get_rect().colliderect(projectile_rect):
                        alien.alive = False
                        self.player.score += alien.points * self.wave
                        projectile.active = False

                        # Check if wave is complete
                        if all(not alien.alive for alien in self.aliens):
                            self.wave_complete = True
                            self.player.score += 100 * self.wave
                        break
            else:
                # Alien projectile hits player
                if self.player.get_rect().colliderect(projectile_rect):
                    if self.player.take_damage():
                        projectile.active = False
                        if self.player.lives <= 0:
                            self.game_over = True

                # Alien projectile hits shields
                for shield in self.shields:
                    if shield.check_collision(projectile_rect):
                        projectile.active = False
                        break

        # Update gravity well projectile count
        self.gravity_well.projectile_count = projectile_count_in_well

    def draw(self):
        self.screen.fill(BLACK)

        # Draw starfield background
        for i in range(100):
            x = (i * 17) % SCREEN_WIDTH
            y = (i * 23) % SCREEN_HEIGHT
            size = 1 if i % 3 == 0 else 2
            brightness = random.randint(150, 255)
            pygame.draw.circle(self.screen, (brightness, brightness, brightness),
                               (x, y), size)

        # Draw game elements
        self.gravity_well.draw(self.screen)

        for shield in self.shields:
            shield.draw(self.screen)

        for alien in self.aliens:
            alien.draw(self.screen)

        for projectile in self.projectiles:
            projectile.draw(self.screen)

        self.player.draw(self.screen)

        # Draw UI
        self.draw_ui()

        # Draw game over screen
        if self.game_over:
            self.draw_game_over()
        elif self.wave_complete:
            self.draw_wave_complete()

        pygame.display.flip()

    def draw_ui(self):
        # Score
        score_text = self.font.render(f"SCORE: {self.player.score:05d}", True, GREEN)
        self.screen.blit(score_text, (10, 10))

        # Lives
        lives_text = self.font.render(f"LIVES: {self.player.lives}", True, GREEN)
        self.screen.blit(lives_text, (SCREEN_WIDTH - 120, 10))

        # Wave
        wave_text = self.font.render(f"WAVE: {self.wave}", True, YELLOW)
        self.screen.blit(wave_text, (SCREEN_WIDTH // 2 - 50, 10))

        # Controls help
        controls = [
            "LEFT/RIGHT: Move",
            "SPACE: Shoot",
            "G: Gravity Well (10s cooldown)"
        ]

        for i, text in enumerate(controls):
            control_text = self.small_font.render(text, True, (150, 150, 150))
            self.screen.blit(control_text, (10, SCREEN_HEIGHT - 80 + i * 20))

        # Gravity well explanation
        if self.gravity_well.state == GravityWellState.INACTIVE:
            well_text = self.small_font.render("Gravity Well: Bends all projectiles!", True, CYAN)
            self.screen.blit(well_text, (SCREEN_WIDTH // 2 - 150, SCREEN_HEIGHT - 40))

    def draw_game_over(self):
        # Semi-transparent overlay
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self.screen.blit(overlay, (0, 0))

        # Game over text
        game_over_font = pygame.font.Font(None, 72)
        game_over_text = game_over_font.render("GAME OVER", True, RED)
        self.screen.blit(game_over_text,
                         (SCREEN_WIDTH // 2 - game_over_text.get_width() // 2,
                          SCREEN_HEIGHT // 2 - 100))

        # Final score
        score_text = self.font.render(f"FINAL SCORE: {self.player.score}", True, YELLOW)
        self.screen.blit(score_text,
                         (SCREEN_WIDTH // 2 - score_text.get_width() // 2,
                          SCREEN_HEIGHT // 2))

        # Wave reached
        wave_text = self.font.render(f"WAVES SURVIVED: {self.wave}", True, GREEN)
        self.screen.blit(wave_text,
                         (SCREEN_WIDTH // 2 - wave_text.get_width() // 2,
                          SCREEN_HEIGHT // 2 + 40))

        # Restart instructions
        restart_text = self.font.render("Press R to restart or ESC to quit", True, WHITE)
        self.screen.blit(restart_text,
                         (SCREEN_WIDTH // 2 - restart_text.get_width() // 2,
                          SCREEN_HEIGHT // 2 + 100))

    def draw_wave_complete(self):
        # Semi-transparent overlay
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 50, 100))
        self.screen.blit(overlay, (0, 0))

        # Wave complete text
        wave_font = pygame.font.Font(None, 64)
        wave_text = wave_font.render(f"WAVE {self.wave} COMPLETE!", True, YELLOW)
        self.screen.blit(wave_text,
                         (SCREEN_WIDTH // 2 - wave_text.get_width() // 2,
                          SCREEN_HEIGHT // 2 - 50))

        # Next wave countdown
        countdown = 3 - self.wave_timer // 60
        countdown_text = self.font.render(f"Next wave in: {countdown}", True, GREEN)
        self.screen.blit(countdown_text,
                         (SCREEN_WIDTH // 2 - countdown_text.get_width() // 2,
                          SCREEN_HEIGHT // 2 + 20))

    def run(self):
        running = True

        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_r:
                        self.reset_game()

            keys = pygame.key.get_pressed()
            self.update(keys)
            self.draw()
            self.clock.tick(FPS)

        pygame.quit()


if __name__ == "__main__":
    game = Game()
    game.run()