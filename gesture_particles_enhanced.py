import sys
import random
import math
import cv2
import pygame
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

# Initialize Pygame
WIDTH, HEIGHT = 1200, 700
pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("AI Gesture Particles")
clock = pygame.time.Clock()

# Particle System
class Particle:
    def __init__(self, x, y):
        angle = random.uniform(0, 2*math.pi)
        speed = random.uniform(0.5, 2.5)
        self.vx = math.cos(angle)*speed
        self.vy = math.sin(angle)*speed
        self.x = x
        self.y = y
        self.size = random.randint(2, 5)
        self.color = [random.randint(100,255), random.randint(100,255), random.randint(100,255)]
        self.color_shift = random.uniform(0, 2*math.pi)
        self.shape_offset = 0

    def reset_to_center(self):
        self.x = WIDTH//2
        self.y = HEIGHT//2
        self.shape_offset = 0

    def move_to_shape(self, target_x, target_y, mode, time, center_x=None, center_y=None):
        # Spread from center to shape position like atmosphere
        gravity = 0.005  # Reduced gravity
        wind = math.sin(time*0.0005) * 0.1
        
        # Use hand position if in follow mode
        if center_x is None:
            center_x = WIDTH//2
        if center_y is None:
            center_y = HEIGHT//2
        
        if mode == "expand":
            scale = 1.5
        elif mode == "contract":
            scale = 0.7
        elif mode == "follow":
            scale = 1.0
        else:
            scale = 1.0
        
        # Calculate final position
        final_x = center_x + target_x * scale
        final_y = center_y + target_y * scale
        
        if mode == "follow":
            # Follow hand with atmospheric trail
            self.x += (final_x - self.x) * 0.1 + self.vx * 0.2 + wind
            self.vy += gravity * 0.2
            self.y += (final_y - self.y) * 0.1 + self.vy * 0.2
        elif mode == "expand":
            # Expand from hand position (slower)
            self.x += (final_x - self.x) * 0.05 + self.vx * 1.5 + wind
            self.vy += gravity * 0.2
            self.y += (final_y - self.y) * 0.05 + self.vy * 1.5
        elif mode == "contract":
            # Contract to hand position
            self.x += (final_x - self.x) * 0.15
            self.y += (final_y - self.y) * 0.15
        else:
            # Idle - natural spreading from hand position (slower)
            self.x += (final_x - self.x) * 0.05 + self.vx * 0.5 + wind
            self.vy += gravity * 0.3
            self.y += (final_y - self.y) * 0.05 + self.vy * 0.5

    def move(self, mode, time, center_x=None, center_y=None):
        gravity = 0.005  # Reduced gravity
        wind = math.sin(time*0.0005) * 0.1
        
        # Use hand position if in follow mode
        if center_x is None:
            center_x = WIDTH//2
        if center_y is None:
            center_y = HEIGHT//2
        
        if mode == "expand":
            # Expand from hand/center position (slower)
            dx = self.x - center_x
            dy = self.y - center_y
            self.x += self.vx*1.5 + wind + dx * 0.03
            self.vy += gravity * 0.2
            self.y += self.vy*1.5 + dy * 0.03
        elif mode == "contract":
            dx = center_x - self.x
            dy = center_y - self.y
            self.x += dx * 0.05
            self.y += dy * 0.05
        elif mode == "follow":
            # Follow hand position with trail
            dx = center_x - self.x
            dy = center_y - self.y
            self.x += dx * 0.08 + self.vx * 0.2
            self.y += dy * 0.08 + self.vy * 0.2
        else:
            # Idle - spread from hand/center position (slower)
            self.x += self.vx*0.5 + wind
            self.vy += gravity * 0.3
            self.y += self.vy*0.5

    def update_color(self, time):
        self.color[0] = int(150 + 105*math.sin(time*0.001 + self.color_shift))
        self.color[1] = int(150 + 105*math.sin(time*0.0012 + self.color_shift + 2))
        self.color[2] = int(150 + 105*math.sin(time*0.0008 + self.color_shift + 4))

    def draw(self):
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), self.size)

particles = [Particle(WIDTH//2, HEIGHT//2) for _ in range(800)]
mode = "idle"
shape_mode = "none"

# Shape Functions
def heart(t):
    x = 16*math.sin(t)**3
    y = -(13*math.cos(t)-5*math.cos(2*t)-2*math.cos(3*t)-math.cos(4*t))
    return x*12, y*12

def star(t):
    r = 180 if int(t*5/math.pi)%2==0 else 70
    return r*math.cos(t), r*math.sin(t)

def atmosphere(t):
    r = 150 + 30*math.sin(5*t)
    return r*math.cos(t), r*math.sin(t)

def moon(t):
    x = 150*math.cos(t)
    y = 150*math.sin(t)
    if x > 0:
        x *= 0.7
    return x, y

def rabbit(t):
    x = 120*math.cos(t)*math.sin(t)
    y = 150*math.sin(t) - 50*abs(math.sin(2*t))
    return x, y

def dog(t):
    return 140*math.cos(t), 100*math.sin(t)+50*math.sin(3*t)

def cat(t):
    return 130*math.cos(t)+20*math.sin(5*t), 130*math.sin(t)+40*math.sin(7*t)

def earth(t):
    # Earth structure - concentric circles (4 layers)
    layer = int(t / (2*math.pi) * 4) % 4
    if layer == 0:  # Inner core
        r = 50
    elif layer == 1:  # Outer core
        r = 90
    elif layer == 2:  # Mantle
        r = 140
    else:  # Crust
        r = 180
    angle = (t % (2*math.pi/4)) * 4
    return r*math.cos(angle), r*math.sin(angle)

shape_functions = {
    "earth": earth,
    "heart": heart,
    "star": star,
    "atmosphere": atmosphere,
    "moon": moon,
    "rabbit": rabbit,
    "dog": dog,
    "cat": cat
}

# Hand Tracking Setup
base_options = python.BaseOptions(model_asset_path='hand_landmarker.task')
options = vision.HandLandmarkerOptions(base_options=base_options, num_hands=1)
detector = vision.HandLandmarker.create_from_options(options)
cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("ERROR: Cannot access camera")
    sys.exit()

def distance(a, b):
    return math.hypot(a.x - b.x, a.y - b.y)

def count_fingers(lm):
    fingers = 0
    if abs(lm[4].x - lm[2].x) > 0.05:
        fingers += 1
    for tip, pip in [(8,6), (12,10), (16,14), (20,18)]:
        if lm[tip].y < lm[pip].y - 0.02:
            fingers += 1
    return fingers

# Main Loop
shape_list = list(shape_functions.keys())
shape_index = -1
last_shape_change = 0
font = pygame.font.Font(None, 36)
start_time = pygame.time.get_ticks()
last_mode = "idle"
mode_stable_count = 0
hand_center_x = WIDTH//2
hand_center_y = HEIGHT//2
one_finger_shown = False

running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            running = False

    # Camera Processing
    ret, frame = cap.read()
    if ret:
        frame = cv2.flip(frame, 1)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        results = detector.detect(mp_image)

        if results.hand_landmarks:
            lm = results.hand_landmarks[0]
            thumb, index = lm[4], lm[8]
            fingers = count_fingers(lm)
            d = distance(thumb, index)
            
            # Get hand center position (palm center)
            hand_center_x = int(lm[9].x * WIDTH)
            hand_center_y = int(lm[9].y * HEIGHT)
            
            current_mode = "idle"
            
            # Fist (0 fingers) = Follow hand
            if fingers == 0:
                current_mode = "follow"
            # Open palm (4-5 fingers) = Expand
            elif fingers >= 4:
                current_mode = "expand"
            # Pinch (thumb and index close) = Contract
            elif d < 0.04:
                current_mode = "contract"
            
            # Stabilize mode
            if current_mode == last_mode:
                mode_stable_count += 1
                if mode_stable_count > 3:
                    mode = current_mode
            else:
                last_mode = current_mode
                mode_stable_count = 0
            
            # Index finger up (only 1 finger) = Change shape when shown again
            if fingers == 1 and lm[8].y < lm[6].y - 0.03:
                if not one_finger_shown:
                    # First time showing one finger or showing again after hiding
                    shape_index = (shape_index + 1) % len(shape_list)
                    shape_mode = shape_list[shape_index]
                    # Reset particles to center
                    for p in particles:
                        p.reset_to_center()
                    one_finger_shown = True
            else:
                # Not showing one finger anymore, reset flag
                one_finger_shown = False
        else:
            mode = "idle"
            hand_center_x = WIDTH//2
            hand_center_y = HEIGHT//2
            one_finger_shown = False

        # Resize camera feed for corner display
        cam_small = cv2.resize(frame, (240, 180))
        cam_rgb = cv2.cvtColor(cam_small, cv2.COLOR_BGR2RGB)
        cam_surface = pygame.surfarray.make_surface(cam_rgb.swapaxes(0, 1))

    # Draw particles
    screen.fill((0, 0, 0))
    current_time = pygame.time.get_ticks() - start_time

    if shape_mode in shape_functions:
        # Shapes spread from center like atmosphere
        for i, p in enumerate(particles):
            t = i/len(particles)*2*math.pi
            x, y = shape_functions[shape_mode](t)
            
            # Atmospheric spreading to shape (follows hand if in follow mode)
            p.move_to_shape(x, y, mode, current_time, hand_center_x, hand_center_y)
            
            # Reset if too far
            if p.x < -50 or p.x > WIDTH+50 or p.y < -50 or p.y > HEIGHT+50:
                p.reset_to_center()
            
            p.update_color(current_time + i*100)
            p.draw()
    else:
        # No shape - atmospheric spreading (follows hand if in follow mode)
        for i, p in enumerate(particles):
            p.move(mode, current_time, hand_center_x, hand_center_y)
            if p.x < -50 or p.x > WIDTH+50 or p.y < -50 or p.y > HEIGHT+50:
                p.reset_to_center()
            
            p.update_color(current_time + i*100)
            p.draw()

    # Draw camera in top-right corner
    if ret:
        screen.blit(cam_surface, (WIDTH - 250, 10))
        pygame.draw.rect(screen, (255, 255, 255), (WIDTH - 250, 10, 240, 180), 2)

    # Display current mode and shape
    mode_text = font.render(f"Mode: {mode.upper()}", True, (0, 255, 0))
    shape_text = font.render(f"Shape: {shape_mode.upper()}", True, (255, 255, 0))
    gesture_text = font.render(f"Fingers: {fingers if 'fingers' in locals() else 0}", True, (255, 255, 255))
    screen.blit(mode_text, (10, 10))
    screen.blit(shape_text, (10, 50))
    screen.blit(gesture_text, (10, 90))

    pygame.display.flip()
    clock.tick(60)

# Cleanup
cap.release()
pygame.quit()
sys.exit()
