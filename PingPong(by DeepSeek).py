import pygame
import random
import math

# Initialize pygame
pygame.init()

# Constants
WIDTH, HEIGHT = 800, 600
PADDLE_WIDTH, PADDLE_HEIGHT = 15, 100
BALL_SIZE = 15
FPS = 60
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
PADDLE_SPEED = 8
BALL_SPEED = 5

# ORIGINAL TWIST: "Quantum Entanglement"
# When the ball hits a paddle, it creates a quantum echo (temporary ghost ball)
# that moves in the opposite Y-direction. Players must hit both the real ball
# and its echo to prevent the echo from turning into a new real ball.
# If echo reaches opponent's side without being hit, it becomes a real ball,
# creating two balls in play simultaneously.

class QuantumEcho:
    def __init__(self, x, y, direction_x):
        self.x = x
        self.y = y
        self.direction_x = direction_x  # 1 for right, -1 for left
        self.direction_y = random.choice([-1, 1])
        self.speed = BALL_SPEED * 0.8
        self.size = BALL_SIZE
        self.lifetime = 180  # 3 seconds at 60 FPS
        self.age = 0
        self.active = True
        self.alpha = 128  # Semi-transparent
        self.color = (255, 100, 255)  # Purple for echo
    
    def update(self):
        self.x += self.direction_x * self.speed
        self.y += self.direction_y * self.speed
        
        # Wall collision
        if self.y <= 0 or self.y >= HEIGHT - self.size:
            self.direction_y *= -1
            self.y = max(0, min(self.y, HEIGHT - self.size))
        
        self.age += 1
        if self.age >= self.lifetime:
            self.active = False
    
    def draw(self, screen):
        # Create a surface with per-pixel alpha
        ball_surface = pygame.Surface((self.size, self.size), pygame.SRCALPHA)
        pygame.draw.circle(ball_surface, (*self.color, self.alpha), 
                          (self.size//2, self.size//2), self.size//2)
        screen.blit(ball_surface, (self.x, self.y))
        
        # Draw a subtle glow effect
        glow_radius = self.size + 2
        glow_surface = pygame.Surface((glow_radius*2, glow_radius*2), pygame.SRCALPHA)
        pygame.draw.circle(glow_surface, (*self.color, 30), 
                          (glow_radius, glow_radius), glow_radius)
        screen.blit(glow_surface, (self.x - glow_radius + self.size//2, 
                                   self.y - glow_radius + self.size//2))
    
    def check_paddle_collision(self, paddle_rect):
        if not self.active:
            return False
        
        ball_rect = pygame.Rect(self.x, self.y, self.size, self.size)
        if ball_rect.colliderect(paddle_rect):
            self.active = False  # Echo is "caught"
            return True
        return False

class Paddle:
    def __init__(self, x, y):
        self.rect = pygame.Rect(x, y, PADDLE_WIDTH, PADDLE_HEIGHT)
        self.score = 0
    
    def move(self, direction):
        self.rect.y += direction * PADDLE_SPEED
        self.rect.y = max(0, min(self.rect.y, HEIGHT - PADDLE_HEIGHT))
    
    def draw(self, screen):
        pygame.draw.rect(screen, WHITE, self.rect)
        # Add subtle inner highlight
        highlight = self.rect.copy()
        highlight.width = 3
        pygame.draw.rect(screen, (200, 200, 255), highlight)

class Ball:
    def __init__(self):
        self.reset()
        self.color = WHITE
    
    def reset(self, serving_player=1):
        self.x = WIDTH // 2 - BALL_SIZE // 2
        self.y = HEIGHT // 2 - BALL_SIZE // 2
        # Random angle between -45 and 45 degrees
        angle = random.uniform(-45, 45)
        self.direction_x = 1 if serving_player == 2 else -1
        self.direction_y = math.sin(math.radians(angle))
        self.speed = BALL_SPEED
        
        # Normalize direction vector
        length = math.sqrt(self.direction_x**2 + self.direction_y**2)
        self.direction_x /= length
        self.direction_y /= length
    
    def update(self):
        self.x += self.direction_x * self.speed
        self.y += self.direction_y * self.speed
        
        # Wall collision
        if self.y <= 0 or self.y >= HEIGHT - BALL_SIZE:
            self.direction_y *= -1
            self.y = max(0, min(self.y, HEIGHT - BALL_SIZE))
    
    def check_paddle_collision(self, paddle):
        ball_rect = pygame.Rect(self.x, self.y, BALL_SIZE, BALL_SIZE)
        
        if ball_rect.colliderect(paddle.rect):
            # Calculate bounce angle based on where the ball hits the paddle
            relative_y = (paddle.rect.centery - self.y) / (PADDLE_HEIGHT / 2)
            bounce_angle = relative_y * 60  # Max 60 degree angle
            
            self.direction_x *= -1
            self.direction_y = -math.sin(math.radians(bounce_angle))
            
            # Normalize direction vector
            length = math.sqrt(self.direction_x**2 + self.direction_y**2)
            self.direction_x /= length
            self.direction_y /= length
            
            # Slight speed increase on paddle hit
            self.speed = min(self.speed * 1.05, BALL_SPEED * 1.5)
            
            return True
        return False
    
    def draw(self, screen):
        pygame.draw.circle(screen, self.color, 
                          (int(self.x + BALL_SIZE//2), int(self.y + BALL_SIZE//2)), 
                          BALL_SIZE//2)
        
        # Add a subtle trail effect
        for i in range(3):
            trail_radius = BALL_SIZE//2 - i*2
            if trail_radius <= 0:
                break
            alpha = 100 - i*30
            trail_surface = pygame.Surface((trail_radius*2, trail_radius*2), pygame.SRCALPHA)
            pygame.draw.circle(trail_surface, (255, 255, 255, alpha), 
                              (trail_radius, trail_radius), trail_radius)
            trail_x = self.x + BALL_SIZE//2 - trail_radius - self.direction_x * i * 3
            trail_y = self.y + BALL_SIZE//2 - trail_radius - self.direction_y * i * 3
            screen.blit(trail_surface, (trail_x, trail_y))

class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Quantum Pong - Retro Arcade with Twist")
        self.clock = pygame.time.Clock()
        self.font_large = pygame.font.Font(None, 74)
        self.font_small = pygame.font.Font(None, 36)
        
        self.reset_game()
    
    def reset_game(self):
        self.player1 = Paddle(30, HEIGHT//2 - PADDLE_HEIGHT//2)
        self.player2 = Paddle(WIDTH - 30 - PADDLE_WIDTH, HEIGHT//2 - PADDLE_HEIGHT//2)
        self.ball = Ball()
        self.balls = [self.ball]  # Can have multiple balls due to quantum echoes
        self.echoes = []
        self.last_scorer = 1
        self.game_over = False
        self.winner = None
    
    def spawn_echo(self, x, y, direction_x):
        """Create a quantum echo from a paddle hit"""
        echo = QuantumEcho(x, y, direction_x)
        self.echoes.append(echo)
    
    def update(self):
        if self.game_over:
            return
        
        # Update all balls
        for ball in self.balls[:]:  # Use slice copy for safe removal
            ball.update()
            
            # Check if ball goes off screen
            if ball.x < 0:
                self.player2.score += 1
                if ball in self.balls:
                    self.balls.remove(ball)
                self.last_scorer = 2
            elif ball.x > WIDTH:
                self.player1.score += 1
                if ball in self.balls:
                    self.balls.remove(ball)
                self.last_scorer = 1
            
            # Check paddle collisions for each ball
            if ball.check_paddle_collision(self.player1):
                # Spawn echo going right when player1 hits
                self.spawn_echo(ball.x, ball.y, 1)
            elif ball.check_paddle_collision(self.player2):
                # Spawn echo going left when player2 hits
                self.spawn_echo(ball.x, ball.y, -1)
        
        # Update all echoes
        for echo in self.echoes[:]:  # Use slice copy for safe removal
            echo.update()
            
            # Check if echo reaches opponent's side without being caught
            if echo.direction_x > 0 and echo.x > WIDTH:
                # Echo becomes a real ball for player2's side
                new_ball = Ball()
                new_ball.x = echo.x
                new_ball.y = echo.y
                new_ball.direction_x = -1  # Goes back toward player1
                new_ball.direction_y = echo.direction_y
                new_ball.speed = BALL_SPEED
                new_ball.color = (255, 200, 200)  # Pink tint for echo-turned-real
                self.balls.append(new_ball)
                echo.active = False
            elif echo.direction_x < 0 and echo.x < 0:
                # Echo becomes a real ball for player1's side
                new_ball = Ball()
                new_ball.x = echo.x
                new_ball.y = echo.y
                new_ball.direction_x = 1  # Goes back toward player2
                new_ball.direction_y = echo.direction_y
                new_ball.speed = BALL_SPEED
                new_ball.color = (200, 200, 255)  # Blue tint for echo-turned-real
                self.balls.append(new_ball)
                echo.active = False
            
            # Check if echo hits a paddle
            if echo.direction_x > 0:
                if echo.check_paddle_collision(self.player2.rect):
                    self.player2.score += 1  # Bonus point for catching echo
            else:
                if echo.check_paddle_collision(self.player1.rect):
                    self.player1.score += 1  # Bonus point for catching echo
            
            # Remove inactive echoes
            if not echo.active:
                self.echoes.remove(echo)
        
        # Add a new ball if all balls are gone
        if not self.balls:
            self.ball.reset(self.last_scorer)
            self.balls.append(self.ball)
        
        # Check win condition
        if self.player1.score >= 11 or self.player2.score >= 11:
            self.game_over = True
            self.winner = 1 if self.player1.score >= 11 else 2
    
    def draw(self):
        self.screen.fill(BLACK)
        
        # Draw center line with dotted pattern
        for y in range(0, HEIGHT, 20):
            pygame.draw.rect(self.screen, (50, 50, 50), 
                            (WIDTH//2 - 1, y, 2, 10))
        
        # Draw paddles
        self.player1.draw(self.screen)
        self.player2.draw(self.screen)
        
        # Draw all balls
        for ball in self.balls:
            ball.draw(self.screen)
        
        # Draw all echoes
        for echo in self.echoes:
            echo.draw(self.screen)
        
        # Draw scores with retro 7-segment display style
        score1_text = self.font_large.render(str(self.player1.score), True, WHITE)
        score2_text = self.font_large.render(str(self.player2.score), True, WHITE)
        self.screen.blit(score1_text, (WIDTH//4 - score1_text.get_width()//2, 20))
        self.screen.blit(score2_text, (3*WIDTH//4 - score2_text.get_width()//2, 20))
        
        # Draw quantum echo counter
        echo_text = self.font_small.render(f"Echoes: {len(self.echoes)}", True, (255, 100, 255))
        self.screen.blit(echo_text, (WIDTH//2 - echo_text.get_width()//2, HEIGHT - 40))
        
        # Draw instructions
        if not self.game_over:
            inst_text = self.font_small.render("Quantum Twist: Hit both ball and echo!", True, (150, 150, 255))
            self.screen.blit(inst_text, (WIDTH//2 - inst_text.get_width()//2, 10))
            
            # Draw key instructions
            key_text = self.font_small.render("P1: W/S  |  P2: UP/DOWN  |  R: Reset  |  ESC: Quit", True, (100, 100, 100))
            self.screen.blit(key_text, (WIDTH//2 - key_text.get_width()//2, HEIGHT - 80))
        else:
            # Draw game over message
            win_text = self.font_large.render(f"PLAYER {self.winner} WINS!", True, 
                                            (255, 255, 0) if self.winner == 1 else (0, 255, 255))
            self.screen.blit(win_text, (WIDTH//2 - win_text.get_width()//2, HEIGHT//2 - 50))
            
            restart_text = self.font_small.render("Press R to restart or ESC to quit", True, WHITE)
            self.screen.blit(restart_text, (WIDTH//2 - restart_text.get_width()//2, HEIGHT//2 + 30))
        
        # Draw multiple ball warning
        if len(self.balls) > 1:
            warning_text = self.font_small.render(f"MULTIPLE BALLS: {len(self.balls)}", True, (255, 50, 50))
            self.screen.blit(warning_text, (WIDTH//2 - warning_text.get_width()//2, HEIGHT//2 - 150))
        
        pygame.display.flip()
    
    def run(self):
        running = True
        
        while running:
            # Handle events
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_r:
                        self.reset_game()
            
            # Handle paddle movement
            keys = pygame.key.get_pressed()
            if keys[pygame.K_w]:
                self.player1.move(-1)
            if keys[pygame.K_s]:
                self.player1.move(1)
            if keys[pygame.K_UP]:
                self.player2.move(-1)
            if keys[pygame.K_DOWN]:
                self.player2.move(1)
            
            # Update game state
            self.update()
            
            # Draw everything
            self.draw()
            
            # Cap the frame rate
            self.clock.tick(FPS)
        
        pygame.quit()

if __name__ == "__main__":
    game = Game()
    game.run()