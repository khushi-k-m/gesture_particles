import sys
import random
import math
import numpy as np

# -------- SAFE IMPORTS --------
try:
    import cv2
except Exception:
    print("ERROR: OpenCV not installed. Run -> pip install opencv-python")
    sys.exit()

try:
    import pygame
except Exception:
    print("ERROR: pygame not installed. Run -> pip install pygame")
    sys.exit()

# Mediapipe hand tracking
try:
    import mediapipe as mp
    from mediapipe.tasks import python
    from mediapipe.tasks.python import vision
    mediapipe_available = True
except Exception as e:
    mediapipe_available = False
    print(f"ERROR: Mediapipe not working properly: {e}")
    print("Install with: pip install mediapipe opencv-python")
    sys.exit()

# ---------------- PARTICLE SYSTEM ----------------
WIDTH, HEIGHT = 1200, 700
pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("AI Gesture Particles")
clock = pygame.time.Clock()

class Particle:
    def __init__(self, x, y):
        angle = random.uniform(0, 2*math.pi)
        speed = random.uniform(0.5, 2.5)
        self.vx = math.cos(angle)*speed
        self.vy = math.sin(angle)*speed
        self.x = x
        self.y = y
        self.size = random.randint(2,5)
        self.color = [random.randint(100,255), random.randint(100,255), random.randint(100,255)]
        self.color_shift = random.uniform(0, 2*math.pi)
        self.life = random.uniform(0, 100)

    def reset_to_center(self):
        self.x = WIDTH//2 + random.uniform(-10, 10)
        self.y = HEIGHT//2 + random.uniform(-10, 10)
        angle = random.uniform(0, 2*math.pi)
        speed = random.uniform(0.5, 2.5)
        self.vx = math.cos(angle)*speed
        self.vy = math.sin(angle)*speed

    def move(self, mode, time):
        # Natural physics
        gravity = 0.02
        wind = math.sin(time*0.0005) * 0.1
        
        if mode == "expand":
            self.x += self.vx*2.5 + wind
            self.vy += gravity * 0.5
            self.y += self.vy*2.5
        elif mode == "contract":
            dx = WIDTH//2 - self.x
            dy = HEIGHT//2 - self.y
            self.x += dx * 0.05
            self.y += dy * 0.05
        else:
            # Natural idle spreading with gravity and wind
            self.x += self.vx*0.8 + wind
            self.vy += gravity
            self.y += self.vy*0.8
        
        self.life += 1

    def update_color(self, time):
        self.color[0] = int(150 + 105*math.sin(time*0.001 + self.color_shift))
        self.color[1] = int(150 + 105*math.sin(time*0.0012 + self.color_shift + 2))
        self.color[2] = int(150 + 105*math.sin(time*0.0008 + self.color_shift + 4))

    def draw(self):
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), self.size)

particles = [Particle(WIDTH//2, HEIGHT//2) for _ in range(800)]
mode = "idle"
shape_mode = "none"

# ---------------- SHAPE FUNCTIONS ----------------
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

shape_functions = {
    "heart": heart,
    "star": star,
    "atmosphere": atmosphere,
    "moon": moon,
    "rabbit": rabbit,
    "dog": dog,
    "cat": cat
}

# ---------------- HAND TRACKING ----------------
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
    # Thumb (check if extended)
    if abs(lm[4].x - lm[2].x) > 0.05:
        fingers += 1
    # Other fingers (check if tip is above pip joint)
    for tip, pip in [(8,6), (12,10), (16,14), (20,18)]:
        if lm[tip].y < lm[pip].y - 0.02:
            fingers += 1
    return fingers

# ---------------- MAIN LOOP ----------------
running = True
shape_list = list(shape_functions.keys())
shape_index = -1
last_shape_change = 0
last_mode = "idle"
mode_stable_count = 0
font = pygame.font.Font(None, 36)
start_time = pygame.time.get_ticks()
prev_mode = "idle"
prev_shape = "none"

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            running = False

    # Camera gesture control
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
            
            # Determine current gesture
            current_mode = "idle"
            
            # Open palm (4-5 fingers) = Expand
            if fingers >= 4:
                current_mode = "expand"
            # Pinch (thumb and index very close) = Contract
            elif d < 0.04:
                current_mode = "contract"
            
            # Stabilize mode changes (require 3 consecutive frames)
            if current_mode == last_mode:
                mode_stable_count += 1
                if mode_stable_count > 3:
                    mode = current_mode
            else:
                last_mode = current_mode
                mode_stable_count = 0
            
            # Index finger up (only 1 finger) = Change shape
            if fingers == 1 and lm[8].y < lm[6].y - 0.03:
                current_time = pygame.time.get_ticks()
                if current_time - last_shape_change > 1000:
                    shape_index = (shape_index + 1) % len(shape_list)
                    shape_mode = shape_list[shape_index]
                    last_shape_change = current_time
                    # Reset particles to center when shape changes
                    for p in particles:
                        p.reset_to_center()
                    print(f"Shape changed to: {shape_mode}")
        else:
            mode = "idle"

        # Resize camera for corner display
        cam_small = cv2.resize(frame, (240, 180))
        cam_rgb = cv2.cvtColor(cam_small, cv2.COLOR_BGR2RGB)
        cam_surface = pygame.surfarray.make_surface(cam_rgb.swapaxes(0, 1))

    # Draw particles
    screen.fill((0,0,0))
    current_time = pygame.time.get_ticks() - start_time

    if shape_mode != "none" and shape_mode in shape_functions:
        # When in shape mode, particles spread to form shape
        for i,p in enumerate(particles):
            t = i/len(particles)*2*math.pi
            x,y = shape_functions[shape_mode](t)
            
            # Apply expand/contract to shape
            if mode == "expand":
                scale = 1.5
            elif mode == "contract":
                scale = 0.7
            else:
                scale = 1.0
            
            target_x = WIDTH//2 + x*scale
            target_y = HEIGHT//2 + y*scale
            
            # Smooth spreading to shape position
            p.x += (target_x - p.x) * 0.15
            p.y += (target_y - p.y) * 0.15
            
            # Update colors
            p.update_color(current_time + i*100)
            p.draw()
    else:
        # In idle mode (no shape), particles spread naturally like nature
        for i, p in enumerate(particles):
            p.move(mode, current_time)
            # When particle goes off screen, reset to center for continuous spreading
            if p.x < -50 or p.x > WIDTH+50 or p.y < -50 or p.y > HEIGHT+50:
                p.reset_to_center()
            
            # Update colors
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
