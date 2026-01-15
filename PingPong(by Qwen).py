import pygame
import sys
import math
import random

# Initialize pygame
pygame.init()

# Constants
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
PADDLE_WIDTH = 15
PADDLE_HEIGHT = 100
BALL_SIZE = 15
PADDLE_SPEED = 7
MAX_BALL_SPEED = 12
MIN_BALL_SPEED = 5
SCORE_TO_WIN = 7

# Colors (retro palette)
BACKGROUND = (10, 10, 30)
PADDLE_COLOR = (0, 200, 255)  # Cyan
BALL_COLOR = (255, 255, 100)  # Yellow
TEXT_COLOR = (0, 255, 150)    # Green
WALL_COLOR = (255, 50, 100)   # Pink

# Set up display
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Retro Pong with Momentum Twist")
clock = pygame.time.Clock()
font = pygame.font.SysFont('monospace', 32)
small_font = pygame.font.SysFont('monospace', 20)

class Paddle:
    def __init__(self, x, is_left):
        self.rect = pygame.Rect(x, SCREEN_HEIGHT // 2 - PADDLE_HEIGHT // 2, PADDLE_WIDTH, PADDLE_HEIGHT)
        self.is_left = is_left
        self.velocity = 0
        self.momentum = 0  # Accumulated momentum from ball hits

    def update(self, keys):
        # Handle input
        if self.is_left:
            up_key, down_key = pygame.K_w, pygame.K_s
        else:
            up_key, down_key = pygame.K_UP, pygame.K_DOWN

        self.velocity = 0
        if keys[up_key] and self.rect.top > 0:
            self.velocity = -PADDLE_SPEED
        if keys[down_key] and self.rect.bottom < SCREEN_HEIGHT:
            self.velocity = PADDLE_SPEED

        # Apply momentum effect: paddle moves slightly even after key release
        if self.velocity == 0 and abs(self.momentum) > 0.1:
            self.velocity = self.momentum * 0.3
            self.momentum *= 0.9  # Decay momentum
        else:
            self.momentum = 0

        self.rect.y += self.velocity
        self.rect.clamp_ip(screen.get_rect())

    def draw(self):
        pygame.draw.rect(screen, PADDLE_COLOR, self.rect)
        # Draw momentum indicator as a small bar below paddle
        if abs(self.momentum) > 0.5:
            indicator_width = min(40, abs(self.momentum) * 2)
            indicator_x = self.rect.centerx - indicator_width // 2
            indicator_y = self.rect.bottom + 5
            pygame.draw.rect(screen, TEXT_COLOR, 
                           (indicator_x, indicator_y, indicator_width, 3))

class Ball:
    def __init__(self):
        self.reset()
        
    def reset(self):
        self.rect = pygame.Rect(SCREEN_WIDTH // 2 - BALL_SIZE // 2,
                               SCREEN_HEIGHT // 2 - BALL_SIZE // 2,
                               BALL_SIZE, BALL_SIZE)
        angle = random.uniform(math.pi/4, 3*math.pi/4)
        if random.choice([True, False]):
            angle += math.pi
        speed = random.uniform(MIN_BALL_SPEED, MAX_BALL_SPEED * 0.7)
        self.dx = math.cos(angle) * speed
        self.dy = math.sin(angle) * speed
        
    def update(self, left_paddle, right_paddle):
        # Move ball
        self.rect.x += self.dx
        self.rect.y += self.dy
        
        # Top/bottom wall collision
        if self.rect.top <= 0 or self.rect.bottom >= SCREEN_HEIGHT:
            self.dy = -self.dy
            self.rect.clamp_ip(screen.get_rect())
            
        # Paddle collision
        if self.dx < 0 and self.rect.colliderect(left_paddle.rect):
            self.handle_paddle_collision(left_paddle)
        elif self.dx > 0 and self.rect.colliderect(right_paddle.rect):
            self.handle_paddle_collision(right_paddle)
            
        # Out of bounds
        if self.rect.left <= 0:
            return 'right'
        elif self.rect.right >= SCREEN_WIDTH:
            return 'left'
            
        return None
        
    def handle_paddle_collision(self, paddle):
        # Calculate hit position (-1 to 1, where 0 is center)
        relative_intersect_y = (paddle.rect.centery - self.rect.centery) / (PADDLE_HEIGHT / 2)
        relative_intersect_y = max(-1, min(1, relative_intersect_y))
        
        # Calculate bounce angle
        bounce_angle = relative_intersect_y * (math.pi / 3)  # Max 60 degrees
        
        # Determine direction based on paddle side
        if paddle.is_left:
            new_dx = abs(self.dx)
        else:
            new_dx = -abs(self.dx)
            
        new_dy = -math.sin(bounce_angle) * abs(self.dx)
        
        # Increase speed slightly (but cap it)
        current_speed = math.sqrt(self.dx**2 + self.dy**2)
        new_speed = min(current_speed * 1.05, MAX_BALL_SPEED)
        
        # Normalize and apply new speed
        magnitude = math.sqrt(new_dx**2 + new_dy**2)
        if magnitude > 0:
            self.dx = (new_dx / magnitude) * new_speed
            self.dy = (new_dy / magnitude) * new_speed
            
        # Transfer momentum to paddle
        paddle.momentum += self.dy * 0.3
        
    def draw(self):
        pygame.draw.rect(screen, BALL_COLOR, self.rect)
        # Add simple trail effect
        for i in range(3):
            alpha = 100 - i * 30
            size = BALL_SIZE - i * 2
            if size > 0:
                trail_rect = pygame.Rect(
                    self.rect.centerx - size//2 - self.dx * i * 0.7,
                    self.rect.centery - size//2 - self.dy * i * 0.7,
                    size, size
                )
                s = pygame.Surface((size, size), pygame.SRCALPHA)
                pygame.draw.rect(s, (*BALL_COLOR, alpha), (0, 0, size, size))
                screen.blit(s, trail_rect.topleft)

def draw_center_line():
    for y in range(0, SCREEN_HEIGHT, 20):
        pygame.draw.rect(screen, WALL_COLOR, (SCREEN_WIDTH//2 - 2, y, 4, 10))

def main():
    left_paddle = Paddle(30, True)
    right_paddle = Paddle(SCREEN_WIDTH - 30 - PADDLE_WIDTH, False)
    ball = Ball()
    
    left_score = 0
    right_score = 0
    
    running = True
    game_over = False
    winner = None
    
    while running:
        # Event handling
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_r and game_over:
                    # Reset game
                    left_score = 0
                    right_score = 0
                    ball.reset()
                    game_over = False
                    winner = None
                    
        if not game_over:
            # Update game state
            keys = pygame.key.get_pressed()
            left_paddle.update(keys)
            right_paddle.update(keys)
            
            scoring_player = ball.update(left_paddle, right_paddle)
            if scoring_player == 'left':
                left_score += 1
                ball.reset()
            elif scoring_player == 'right':
                right_score += 1
                ball.reset()
                
            # Check win condition
            if left_score >= SCORE_TO_WIN:
                game_over = True
                winner = "LEFT PLAYER"
            elif right_score >= SCORE_TO_WIN:
                game_over = True
                winner = "RIGHT PLAYER"
        
        # Drawing
        screen.fill(BACKGROUND)
        draw_center_line()
        
        left_paddle.draw()
        right_paddle.draw()
        ball.draw()
        
        # Draw scores
        left_text = font.render(str(left_score), True, TEXT_COLOR)
        right_text = font.render(str(right_score), True, TEXT_COLOR)
        screen.blit(left_text, (SCREEN_WIDTH//4, 20))
        screen.blit(right_text, (3*SCREEN_WIDTH//4 - right_text.get_width(), 20))
        
        # Draw instructions
        if not game_over:
            instr = small_font.render("W/S and UP/DOWN to move", True, TEXT_COLOR)
            screen.blit(instr, (SCREEN_WIDTH//2 - instr.get_width()//2, SCREEN_HEIGHT - 30))
        else:
            win_text = font.render(f"{winner} WINS!", True, TEXT_COLOR)
            restart_text = small_font.render("Press R to restart", True, TEXT_COLOR)
            screen.blit(win_text, (SCREEN_WIDTH//2 - win_text.get_width()//2, SCREEN_HEIGHT//2 - 20))
            screen.blit(restart_text, (SCREEN_WIDTH//2 - restart_text.get_width()//2, SCREEN_HEIGHT//2 + 20))
            
        # Draw twist explanation
        twist_text = small_font.render("TWIST: Paddles gain momentum from ball hits!", True, WALL_COLOR)
        screen.blit(twist_text, (SCREEN_WIDTH//2 - twist_text.get_width()//2, 5))
        
        pygame.display.flip()
        clock.tick(60)
    
    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()