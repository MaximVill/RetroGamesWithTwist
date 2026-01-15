import pygame
import sys
import random
import math

# Initialize pygame
pygame.init()

# Constants
SCREEN_WIDTH = 640
SCREEN_HEIGHT = 480
GRID_SIZE = 20
GRID_WIDTH = SCREEN_WIDTH // GRID_SIZE
GRID_HEIGHT = SCREEN_HEIGHT // GRID_SIZE
FPS = 10

# Colors (retro palette)
BACKGROUND = (10, 10, 30)
SNAKE_COLOR = (0, 255, 100)  # Bright green
FOOD_COLOR = (255, 50, 50)  # Red
TEXT_COLOR = (0, 200, 255)  # Cyan
WALL_COLOR = (200, 200, 50)  # Yellow
TAIL_COLOR = (0, 180, 70)  # Darker green

# Directions
UP = (0, -1)
DOWN = (0, 1)
LEFT = (-1, 0)
RIGHT = (1, 0)


class Snake:
    def __init__(self):
        self.reset()

    def reset(self):
        self.length = 3
        self.positions = [(GRID_WIDTH // 2, GRID_HEIGHT // 2)]
        self.direction = RIGHT
        self.score = 0
        self.grow_to = 3

    def get_head_position(self):
        return self.positions[0]

    def update(self):
        head = self.get_head_position()
        x, y = self.direction
        new_x = (head[0] + x)
        new_y = (head[1] + y)
        new_position = (new_x, new_y)

        # Check collision with walls
        if (new_x < 0 or new_x >= GRID_WIDTH or
                new_y < 0 or new_y >= GRID_HEIGHT):
            return False

        # Check collision with self
        if new_position in self.positions:
            return False

        self.positions.insert(0, new_position)

        # Handle growth
        if len(self.positions) > self.grow_to:
            self.positions.pop()

        return True

    def grow(self):
        self.grow_to += 1
        self.score += 10

    def draw(self, surface):
        for i, pos in enumerate(self.positions):
            color = SNAKE_COLOR if i == 0 else TAIL_COLOR
            rect = pygame.Rect(pos[0] * GRID_SIZE, pos[1] * GRID_SIZE, GRID_SIZE, GRID_SIZE)
            pygame.draw.rect(surface, color, rect)
            pygame.draw.rect(surface, BACKGROUND, rect, 1)

            # Draw eyes on head
            if i == 0:
                eye_size = GRID_SIZE // 5
                # Determine eye positions based on direction
                if self.direction == RIGHT:
                    left_eye = (pos[0] * GRID_SIZE + GRID_SIZE - eye_size - 2, pos[1] * GRID_SIZE + 5)
                    right_eye = (
                    pos[0] * GRID_SIZE + GRID_SIZE - eye_size - 2, pos[1] * GRID_SIZE + GRID_SIZE - 5 - eye_size)
                elif self.direction == LEFT:
                    left_eye = (pos[0] * GRID_SIZE + 2, pos[1] * GRID_SIZE + 5)
                    right_eye = (pos[0] * GRID_SIZE + 2, pos[1] * GRID_SIZE + GRID_SIZE - 5 - eye_size)
                elif self.direction == UP:
                    left_eye = (pos[0] * GRID_SIZE + 5, pos[1] * GRID_SIZE + 2)
                    right_eye = (pos[0] * GRID_SIZE + GRID_SIZE - 5 - eye_size, pos[1] * GRID_SIZE + 2)
                else:  # DOWN
                    left_eye = (pos[0] * GRID_SIZE + 5, pos[1] * GRID_SIZE + GRID_SIZE - eye_size - 2)
                    right_eye = (
                    pos[0] * GRID_SIZE + GRID_SIZE - 5 - eye_size, pos[1] * GRID_SIZE + GRID_SIZE - eye_size - 2)

                pygame.draw.rect(surface, BACKGROUND, (*left_eye, eye_size, eye_size))
                pygame.draw.rect(surface, BACKGROUND, (*right_eye, eye_size, eye_size))


class Food:
    def __init__(self):
        self.position = (0, 0)
        self.respawn()

    def respawn(self, snake_positions=None):
        if snake_positions is None:
            snake_positions = []
        while True:
            x = random.randint(0, GRID_WIDTH - 1)
            y = random.randint(0, GRID_HEIGHT - 1)
            if (x, y) not in snake_positions:
                self.position = (x, y)
                break

    def draw(self, surface):
        rect = pygame.Rect(self.position[0] * GRID_SIZE, self.position[1] * GRID_SIZE, GRID_SIZE, GRID_SIZE)
        pygame.draw.rect(surface, FOOD_COLOR, rect)
        pygame.draw.rect(surface, BACKGROUND, rect, 1)

        # Draw a simple pattern on the food
        inner_rect = pygame.Rect(
            self.position[0] * GRID_SIZE + GRID_SIZE // 4,
            self.position[1] * GRID_SIZE + GRID_SIZE // 4,
            GRID_SIZE // 2,
            GRID_SIZE // 2
        )
        pygame.draw.rect(surface, BACKGROUND, inner_rect)


class TimeBomb:
    """The unique twist: Time Bombs that create temporary safe zones"""

    def __init__(self):
        self.position = (0, 0)
        self.active = False
        self.timer = 0
        self.safe_zone = set()
        self.max_timer = 30  # 3 seconds at 10 FPS

    def activate(self, snake_head, snake_positions):
        if self.active:
            return

        self.position = snake_head
        self.active = True
        self.timer = self.max_timer

        # Create safe zone: 3x3 area around the bomb position
        self.safe_zone.clear()
        for dx in [-1, 0, 1]:
            for dy in [-1, 0, 1]:
                x, y = snake_head[0] + dx, snake_head[1] + dy
                if 0 <= x < GRID_WIDTH and 0 <= y < GRID_HEIGHT:
                    self.safe_zone.add((x, y))

    def update(self):
        if self.active:
            self.timer -= 1
            if self.timer <= 0:
                self.active = False
                self.safe_zone.clear()

    def is_safe(self, position):
        return position in self.safe_zone

    def draw(self, surface):
        if not self.active:
            return

        # Draw pulsing bomb
        pulse = abs(math.sin(pygame.time.get_ticks() * 0.01)) * 0.5 + 0.5
        bomb_color = (
            int(255 * pulse),
            int(50 * (1 - pulse)),
            int(200 * (1 - pulse))
        )

        rect = pygame.Rect(self.position[0] * GRID_SIZE, self.position[1] * GRID_SIZE, GRID_SIZE, GRID_SIZE)
        pygame.draw.rect(surface, bomb_color, rect)
        pygame.draw.rect(surface, BACKGROUND, rect, 1)

        # Draw countdown
        font = pygame.font.SysFont('monospace', 12)
        timer_text = font.render(str(max(0, (self.timer + 5) // 10)), True, BACKGROUND)
        surface.blit(timer_text, (self.position[0] * GRID_SIZE + GRID_SIZE // 2 - timer_text.get_width() // 2,
                                  self.position[1] * GRID_SIZE + GRID_SIZE // 2 - timer_text.get_height() // 2))


def draw_grid(surface):
    for y in range(0, SCREEN_HEIGHT, GRID_SIZE):
        for x in range(0, SCREEN_WIDTH, GRID_SIZE):
            rect = pygame.Rect(x, y, GRID_SIZE, GRID_SIZE)
            pygame.draw.rect(surface, BACKGROUND, rect, 1)


def main():
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Retro Snake with Time Bomb Twist")
    clock = pygame.time.Clock()

    snake = Snake()
    food = Food()
    time_bomb = TimeBomb()

    # Font setup
    font = pygame.font.SysFont('monospace', 24)
    small_font = pygame.font.SysFont('monospace', 16)

    running = True
    game_over = False

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if game_over:
                    if event.key == pygame.K_r:
                        snake.reset()
                        food.respawn(snake.positions)
                        time_bomb.active = False
                        game_over = False
                    elif event.key == pygame.K_ESCAPE:
                        running = False
                else:
                    # Handle snake direction with restriction (can't reverse)
                    if event.key == pygame.K_UP and snake.direction != DOWN:
                        snake.direction = UP
                    elif event.key == pygame.K_DOWN and snake.direction != UP:
                        snake.direction = DOWN
                    elif event.key == pygame.K_LEFT and snake.direction != RIGHT:
                        snake.direction = LEFT
                    elif event.key == pygame.K_RIGHT and snake.direction != LEFT:
                        snake.direction = RIGHT
                    elif event.key == pygame.K_SPACE:
                        # Activate time bomb (the unique twist!)
                        time_bomb.activate(snake.get_head_position(), snake.positions)

        if not game_over:
            # Update game state
            if not snake.update():
                game_over = True

            # Check food collision
            if snake.get_head_position() == food.position:
                snake.grow()
                food.respawn(snake.positions)

            # Update time bomb
            time_bomb.update()

            # Check if snake is in safe zone for collision purposes
            head_pos = snake.get_head_position()
            in_safe_zone = time_bomb.is_safe(head_pos)

            # Additional collision check: if not in safe zone, check self-collision
            if not in_safe_zone and head_pos in snake.positions[1:]:
                game_over = True

        # Drawing
        screen.fill(BACKGROUND)
        draw_grid(screen)

        # Draw walls
        pygame.draw.rect(screen, WALL_COLOR, (0, 0, SCREEN_WIDTH, GRID_SIZE))  # Top
        pygame.draw.rect(screen, WALL_COLOR, (0, SCREEN_HEIGHT - GRID_SIZE, SCREEN_WIDTH, GRID_SIZE))  # Bottom
        pygame.draw.rect(screen, WALL_COLOR, (0, 0, GRID_SIZE, SCREEN_HEIGHT))  # Left
        pygame.draw.rect(screen, WALL_COLOR, (SCREEN_WIDTH - GRID_SIZE, 0, GRID_SIZE, SCREEN_HEIGHT))  # Right

        snake.draw(screen)
        food.draw(screen)
        time_bomb.draw(screen)

        # Draw score
        score_text = font.render(f"Score: {snake.score}", True, TEXT_COLOR)
        screen.blit(score_text, (10, 10))

        # Draw instructions
        if not game_over:
            instr = small_font.render("Arrows: Move | SPACE: Time Bomb", True, TEXT_COLOR)
            screen.blit(instr, (SCREEN_WIDTH - instr.get_width() - 10, 10))
            bomb_info = small_font.render("Bomb creates 3x3 safe zone for 3s", True, TEXT_COLOR)
            screen.blit(bomb_info, (SCREEN_WIDTH // 2 - bomb_info.get_width() // 2, SCREEN_HEIGHT - 25))
        else:
            game_over_text = font.render("GAME OVER", True, (255, 100, 100))
            restart_text = small_font.render("Press R to Restart, ESC to Quit", True, TEXT_COLOR)
            screen.blit(game_over_text, (SCREEN_WIDTH // 2 - game_over_text.get_width() // 2, SCREEN_HEIGHT // 2 - 30))
            screen.blit(restart_text, (SCREEN_WIDTH // 2 - restart_text.get_width() // 2, SCREEN_HEIGHT // 2 + 10))

        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()