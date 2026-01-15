import pygame
import random
import math
import sys

# Initialize pygame
pygame.init()
pygame.display.set_caption("Chrono-Snake: A Temporal Twist")

# Constants
SCREEN_WIDTH, SCREEN_HEIGHT = 800, 600
GRID_SIZE = 20
GRID_WIDTH = SCREEN_WIDTH // GRID_SIZE
GRID_HEIGHT = SCREEN_HEIGHT // GRID_SIZE
FPS = 60

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GREEN = (50, 205, 50)
RED = (255, 50, 50)
BLUE = (30, 144, 255)
PURPLE = (147, 112, 219)
YELLOW = (255, 215, 0)
DARK_GREEN = (0, 100, 0)
LIGHT_GREEN = (144, 238, 144)

# Direction vectors
UP = (0, -1)
DOWN = (0, 1)
LEFT = (-1, 0)
RIGHT = (1, 0)


class ChronoApple:
    """Special apple that creates a time loop when eaten"""

    def __init__(self):
        self.position = (0, 0)
        self.color = PURPLE
        self.glow_phase = 0
        self.spawn_time = 0
        self.active = False
        self.loop_duration = 150  # 2.5 seconds at 60 FPS

    def spawn(self, occupied_positions):
        """Find a random position not occupied by the snake"""
        while True:
            pos = (random.randint(0, GRID_WIDTH - 1),
                   random.randint(0, GRID_HEIGHT - 1))
            if pos not in occupied_positions:
                self.position = pos
                self.active = True
                self.spawn_time = pygame.time.get_ticks()
                break

    def update(self):
        """Update the apple's glow effect"""
        self.glow_phase = (self.glow_phase + 5) % 360

    def draw(self, screen):
        if not self.active:
            return

        x, y = self.position
        center_x = x * GRID_SIZE + GRID_SIZE // 2
        center_y = y * GRID_SIZE + GRID_SIZE // 2

        # Pulsing glow effect
        glow_radius = int(GRID_SIZE * 0.8 + math.sin(math.radians(self.glow_phase)) * 4)

        # Draw glow
        glow_surface = pygame.Surface((GRID_SIZE * 2, GRID_SIZE * 2), pygame.SRCALPHA)
        pygame.draw.circle(glow_surface, (*self.color, 50),
                           (GRID_SIZE, GRID_SIZE), glow_radius + 5)
        screen.blit(glow_surface, (center_x - GRID_SIZE, center_y - GRID_SIZE))

        # Draw apple
        pygame.draw.circle(screen, self.color,
                           (center_x, center_y), glow_radius)

        # Draw hourglass symbol
        hourglass_points = [
            (center_x, center_y - 4),
            (center_x + 4, center_y),
            (center_x - 4, center_y),
            (center_x, center_y + 4)
        ]
        pygame.draw.polygon(screen, YELLOW, hourglass_points)

        # Draw timeline indicator
        if self.active:
            time_left = max(0, self.loop_duration - (pygame.time.get_ticks() - self.spawn_time) // 16.67)
            bar_width = int((time_left / self.loop_duration) * (GRID_SIZE * 1.5))
            pygame.draw.rect(screen, YELLOW,
                             (center_x - GRID_SIZE // 2, center_y - GRID_SIZE - 10,
                              bar_width, 3))


class Food:
    """Regular food for the snake"""

    def __init__(self):
        self.position = (0, 0)
        self.color = RED
        self.active = False

    def spawn(self, occupied_positions):
        """Find a random position not occupied by the snake"""
        while True:
            pos = (random.randint(0, GRID_WIDTH - 1),
                   random.randint(0, GRID_HEIGHT - 1))
            if pos not in occupied_positions:
                self.position = pos
                self.active = True
                break

    def draw(self, screen):
        if not self.active:
            return

        x, y = self.position
        rect = pygame.Rect(x * GRID_SIZE, y * GRID_SIZE, GRID_SIZE, GRID_SIZE)

        # Draw apple shape
        pygame.draw.circle(screen, self.color, rect.center, GRID_SIZE // 2 - 2)

        # Draw stem
        stem_rect = pygame.Rect(rect.centerx - 2, rect.top - 3, 4, 6)
        pygame.draw.rect(screen, DARK_GREEN, stem_rect)

        # Draw leaf
        leaf_points = [
            (rect.centerx + 2, rect.top + 2),
            (rect.centerx + 6, rect.top),
            (rect.centerx + 4, rect.top + 4)
        ]
        pygame.draw.polygon(screen, LIGHT_GREEN, leaf_points)


class TimeSegment:
    """Represents a segment in the time loop"""

    def __init__(self, position, direction, color_offset):
        self.position = position
        self.direction = direction
        self.color_offset = color_offset
        self.age = 0
        self.max_age = 150  # Matches chrono apple duration

    def update(self):
        self.age += 1

    def get_color(self):
        """Get fading color based on age"""
        fade = max(0, 255 - (self.age / self.max_age) * 200)
        return (50, int(fade), 50)

    def is_expired(self):
        return self.age >= self.max_age


class Snake:
    def __init__(self):
        self.reset()

    def reset(self):
        # Start in the middle
        start_x = GRID_WIDTH // 2
        start_y = GRID_HEIGHT // 2
        self.body = [(start_x, start_y), (start_x - 1, start_y), (start_x - 2, start_y)]
        self.direction = RIGHT
        self.next_direction = RIGHT
        self.grow_pending = 0
        self.score = 0
        self.is_alive = True
        self.speed = 8  # Moves per second
        self.move_timer = 0

        # Time loop mechanics
        self.time_loop_active = False
        self.time_loop_segments = []  # Stores past positions during time loop
        self.loop_start_length = 0
        self.loop_start_score = 0

    def get_head_position(self):
        return self.body[0]

    def update(self, delta_time):
        """Update snake position based on time"""
        if not self.is_alive:
            return

        self.move_timer += delta_time

        # Handle movement timing
        move_interval = 1.0 / self.speed
        if self.move_timer >= move_interval:
            self.move_timer -= move_interval

            # Update direction
            self.direction = self.next_direction

            # Save current state for time loop if active
            if self.time_loop_active:
                self.time_loop_segments.append(
                    TimeSegment(self.get_head_position(), self.direction, len(self.time_loop_segments))
                )

                # Remove expired segments
                self.time_loop_segments = [seg for seg in self.time_loop_segments if not seg.is_expired()]

            # Calculate new head position
            head_x, head_y = self.get_head_position()
            dx, dy = self.direction
            new_head = ((head_x + dx) % GRID_WIDTH, (head_y + dy) % GRID_HEIGHT)

            # Check collision with self (excluding time loop considerations)
            if new_head in self.body and not self.time_loop_active:
                self.is_alive = False
                return

            # Move snake
            self.body.insert(0, new_head)

            # Grow if needed
            if self.grow_pending > 0:
                self.grow_pending -= 1
            else:
                self.body.pop()

        # Update time loop segments
        for segment in self.time_loop_segments:
            segment.update()

    def change_direction(self, new_direction):
        """Change direction, preventing 180-degree turns"""
        if (new_direction[0] * -1, new_direction[1] * -1) != self.direction:
            self.next_direction = new_direction

    def grow(self):
        self.grow_pending += 1

    def draw(self, screen):
        # Draw time loop segments first (behind current snake)
        for i, segment in enumerate(self.time_loop_segments):
            seg_color = segment.get_color()
            x, y = segment.position
            segment_rect = pygame.Rect(x * GRID_SIZE, y * GRID_SIZE,
                                       GRID_SIZE, GRID_SIZE)

            # Draw segment with fading effect
            pygame.draw.rect(screen, seg_color, segment_rect)
            pygame.draw.rect(screen, (seg_color[0] // 2, seg_color[1] // 2, seg_color[2] // 2),
                             segment_rect, 1)

            # Draw direction indicator for head segment
            if i == len(self.time_loop_segments) - 1:
                dx, dy = segment.direction
                center_x = x * GRID_SIZE + GRID_SIZE // 2
                center_y = y * GRID_SIZE + GRID_SIZE // 2
                pygame.draw.circle(screen, YELLOW,
                                   (center_x + dx * 4, center_y + dy * 4), 3)

        # Draw current snake body
        for i, (x, y) in enumerate(self.body):
            segment_rect = pygame.Rect(x * GRID_SIZE, y * GRID_SIZE,
                                       GRID_SIZE, GRID_SIZE)

            # Head is brighter
            if i == 0:
                color = GREEN
                # Draw eyes
                eye_size = GRID_SIZE // 5
                dx, dy = self.direction

                # Left eye (from snake's perspective)
                left_eye_x = x * GRID_SIZE + GRID_SIZE // 3
                left_eye_y = y * GRID_SIZE + GRID_SIZE // 3

                # Right eye
                right_eye_x = x * GRID_SIZE + 2 * GRID_SIZE // 3
                right_eye_y = y * GRID_SIZE + GRID_SIZE // 3

                # Adjust eye position based on direction
                if dx != 0:  # Moving horizontally
                    left_eye_y = y * GRID_SIZE + GRID_SIZE // 3
                    right_eye_y = y * GRID_SIZE + 2 * GRID_SIZE // 3
                elif dy == -1:  # Moving up
                    left_eye_x = x * GRID_SIZE + GRID_SIZE // 3
                    right_eye_x = x * GRID_SIZE + 2 * GRID_SIZE // 3
                    left_eye_y = y * GRID_SIZE + GRID_SIZE // 3
                    right_eye_y = y * GRID_SIZE + GRID_SIZE // 3
                else:  # Moving down
                    left_eye_x = x * GRID_SIZE + GRID_SIZE // 3
                    right_eye_x = x * GRID_SIZE + 2 * GRID_SIZE // 3
                    left_eye_y = y * GRID_SIZE + 2 * GRID_SIZE // 3
                    right_eye_y = y * GRID_SIZE + 2 * GRID_SIZE // 3

                pygame.draw.circle(screen, WHITE, (left_eye_x, left_eye_y), eye_size)
                pygame.draw.circle(screen, WHITE, (right_eye_x, right_eye_y), eye_size)
                pygame.draw.circle(screen, BLACK, (left_eye_x, left_eye_y), eye_size // 2)
                pygame.draw.circle(screen, BLACK, (right_eye_x, right_eye_y), eye_size // 2)
            else:
                # Body segments get progressively darker
                darkness = max(100, 255 - i * 20)
                color = (0, darkness, 0)

            pygame.draw.rect(screen, color, segment_rect)

            # Draw segment border
            border_color = (color[0] // 2, color[1] // 2, color[2] // 2)
            pygame.draw.rect(screen, border_color, segment_rect, 1)

            # Draw time loop indicator on segments if loop is active
            if self.time_loop_active and i < len(self.body) - self.loop_start_length:
                pygame.draw.circle(screen, PURPLE,
                                   (x * GRID_SIZE + GRID_SIZE // 2,
                                    y * GRID_SIZE + GRID_SIZE // 2), 3)


class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.clock = pygame.time.Clock()
        self.font_large = pygame.font.Font(None, 74)
        self.font_medium = pygame.font.Font(None, 48)
        self.font_small = pygame.font.Font(None, 32)
        self.reset_game()

    def reset_game(self):
        self.snake = Snake()
        self.food = Food()
        self.chrono_apple = ChronoApple()
        self.game_state = "PLAYING"  # PLAYING, GAME_OVER
        self.spawn_food()
        self.spawn_chrono_apple()

    def spawn_food(self):
        occupied = set(self.snake.body)
        if self.chrono_apple.active:
            occupied.add(self.chrono_apple.position)
        self.food.spawn(occupied)

    def spawn_chrono_apple(self):
        """Spawn a chrono apple at random intervals"""
        if not self.chrono_apple.active and random.random() < 0.01:  # 1% chance each frame
            occupied = set(self.snake.body)
            if self.food.active:
                occupied.add(self.food.position)
            self.chrono_apple.spawn(occupied)

    def check_collisions(self):
        head = self.snake.get_head_position()

        # Check food collision
        if self.food.active and head == self.food.position:
            self.snake.grow()
            self.snake.score += 10
            self.food.active = False
            self.spawn_food()

        # Check chrono apple collision
        if self.chrono_apple.active and head == self.chrono_apple.position:
            self.activate_time_loop()
            self.chrono_apple.active = False
            self.snake.score += 50

        # Check if chrono apple expired
        if self.chrono_apple.active:
            if pygame.time.get_ticks() - self.chrono_apple.spawn_time > self.chrono_apple.loop_duration * 16.67:
                self.chrono_apple.active = False

    def activate_time_loop(self):
        """Activate the time loop mechanic"""
        if not self.snake.time_loop_active:
            self.snake.time_loop_active = True
            self.snake.loop_start_length = len(self.snake.body)
            self.snake.loop_start_score = self.snake.score

            # Clear any existing time loop segments
            self.snake.time_loop_segments = []

    def deactivate_time_loop(self):
        """Deactivate time loop and apply its effects"""
        if self.snake.time_loop_active:
            self.snake.time_loop_active = False

            # If snake collides with its time loop self, it dies
            head = self.snake.get_head_position()
            for segment in self.snake.time_loop_segments:
                if head == segment.position:
                    self.snake.is_alive = False
                    return

            # Otherwise, add the time loop segments to the snake
            for segment in reversed(self.snake.time_loop_segments):
                self.snake.body.append(segment.position)
                self.snake.grow_pending += 1

            self.snake.time_loop_segments = []

    def update(self, delta_time):
        if self.game_state == "PLAYING":
            self.snake.update(delta_time)

            # Update chrono apple
            if self.chrono_apple.active:
                self.chrono_apple.update()

            self.check_collisions()
            self.spawn_chrono_apple()

            # Check if time loop should deactivate (no segments left)
            if self.snake.time_loop_active and len(self.snake.time_loop_segments) == 0:
                self.deactivate_time_loop()

            # Check for expired time loop
            if self.snake.time_loop_active and self.snake.time_loop_segments:
                if self.snake.time_loop_segments[0].is_expired():
                    self.deactivate_time_loop()

            # Check game over
            if not self.snake.is_alive:
                self.game_state = "GAME_OVER"

    def draw(self):
        self.screen.fill(BLACK)

        # Draw grid (subtle)
        for x in range(0, SCREEN_WIDTH, GRID_SIZE):
            pygame.draw.line(self.screen, (20, 20, 20), (x, 0), (x, SCREEN_HEIGHT))
        for y in range(0, SCREEN_HEIGHT, GRID_SIZE):
            pygame.draw.line(self.screen, (20, 20, 20), (0, y), (SCREEN_WIDTH, y))

        # Draw food
        self.food.draw(self.screen)

        # Draw chrono apple
        self.chrono_apple.draw(self.screen)

        # Draw snake
        self.snake.draw(self.screen)

        # Draw UI
        self.draw_ui()

        # Draw game over screen
        if self.game_state == "GAME_OVER":
            self.draw_game_over()

        pygame.display.flip()

    def draw_ui(self):
        # Score
        score_text = self.font_medium.render(f"Score: {self.snake.score}", True, WHITE)
        self.screen.blit(score_text, (10, 10))

        # Length
        length_text = self.font_small.render(f"Length: {len(self.snake.body)}", True, LIGHT_GREEN)
        self.screen.blit(length_text, (10, 60))

        # Time loop indicator
        if self.snake.time_loop_active:
            loop_text = self.font_small.render("TIME LOOP ACTIVE!", True, YELLOW)
            self.screen.blit(loop_text, (SCREEN_WIDTH - loop_text.get_width() - 10, 10))

            # Show how many segments will be added
            segments_text = self.font_small.render(
                f"Loop Segments: {len(self.snake.time_loop_segments)}", True, PURPLE)
            self.screen.blit(segments_text, (SCREEN_WIDTH - segments_text.get_width() - 10, 50))

        # Instructions
        if self.game_state == "PLAYING":
            inst_text = self.font_small.render("Arrow Keys: Move | R: Restart | ESC: Quit", True, (100, 100, 100))
            self.screen.blit(inst_text, (SCREEN_WIDTH // 2 - inst_text.get_width() // 2, SCREEN_HEIGHT - 40))

            # Chrono apple explanation
            if not self.snake.time_loop_active:
                chrono_text = self.font_small.render("Purple Apple: Creates Time Loop!", True, PURPLE)
                self.screen.blit(chrono_text, (SCREEN_WIDTH // 2 - chrono_text.get_width() // 2, 10))

    def draw_game_over(self):
        # Semi-transparent overlay
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self.screen.blit(overlay, (0, 0))

        # Game over text
        game_over_text = self.font_large.render("GAME OVER", True, RED)
        self.screen.blit(game_over_text,
                         (SCREEN_WIDTH // 2 - game_over_text.get_width() // 2,
                          SCREEN_HEIGHT // 2 - 100))

        # Final score
        score_text = self.font_medium.render(f"Final Score: {self.snake.score}", True, WHITE)
        self.screen.blit(score_text,
                         (SCREEN_WIDTH // 2 - score_text.get_width() // 2,
                          SCREEN_HEIGHT // 2 - 20))

        # Final length
        length_text = self.font_medium.render(f"Final Length: {len(self.snake.body)}", True, LIGHT_GREEN)
        self.screen.blit(length_text,
                         (SCREEN_WIDTH // 2 - length_text.get_width() // 2,
                          SCREEN_HEIGHT // 2 + 30))

        # Restart instructions
        restart_text = self.font_small.render("Press R to restart or ESC to quit", True, YELLOW)
        self.screen.blit(restart_text,
                         (SCREEN_WIDTH // 2 - restart_text.get_width() // 2,
                          SCREEN_HEIGHT // 2 + 100))

    def run(self):
        last_time = pygame.time.get_ticks()

        while True:
            # Calculate delta time
            current_time = pygame.time.get_ticks()
            delta_time = (current_time - last_time) / 1000.0  # Convert to seconds
            last_time = current_time

            # Handle events
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()

                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        pygame.quit()
                        sys.exit()

                    if event.key == pygame.K_r:
                        self.reset_game()

                    if self.game_state == "PLAYING":
                        if event.key == pygame.K_UP:
                            self.snake.change_direction(UP)
                        elif event.key == pygame.K_DOWN:
                            self.snake.change_direction(DOWN)
                        elif event.key == pygame.K_LEFT:
                            self.snake.change_direction(LEFT)
                        elif event.key == pygame.K_RIGHT:
                            self.snake.change_direction(RIGHT)

            # Update game state
            self.update(delta_time)

            # Draw everything
            self.draw()

            # Cap the frame rate
            self.clock.tick(FPS)


if __name__ == "__main__":
    game = Game()
    game.run()