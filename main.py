import cv2
import numpy as np
import time
import math
from cvzone.HandTrackingModule import HandDetector
from pynput.keyboard import Controller

cap = cv2.VideoCapture(0)
cap.set(3, 1280)
cap.set(4, 720)

detector = HandDetector(detectionCon=0.75, maxHands=1)
keyboard = Controller()

keys = [
    ["Q","W","E","R","T","Y","U","I","O","P"],
    ["A","S","D","F","G","H","J","K","L",";"],
    ["Z","X","C","V","B","N","M",",",".","/"],
    ["SPACE","BACKSPACE","CLEAR"]
]

frame_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 1280)
frame_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 720)

BOARD_MARGIN_X = 30
BOARD_MARGIN_Y = 30
KEY_GAP_X = 12
KEY_GAP_Y = 18
KEY_HEIGHT = 85
cols = len(keys[0])
available_width = frame_width - 2 * BOARD_MARGIN_X
key_width = max(65, int((available_width - (cols - 1) * KEY_GAP_X) / cols))
keyboard_right = BOARD_MARGIN_X + cols * key_width + (cols - 1) * KEY_GAP_X
total_rows = len(keys)
keyboard_bottom = BOARD_MARGIN_Y + total_rows * KEY_HEIGHT + (total_rows - 1) * KEY_GAP_Y

text_field_top = min(keyboard_bottom + 30, frame_height - 150)
text_field_bottom = min(text_field_top + 120, frame_height - 20)
TEXT_FIELD_LEFT = BOARD_MARGIN_X
TEXT_FIELD_RIGHT = frame_width - BOARD_MARGIN_X


KEY_COLOR = (255, 200, 80)        
KEY_HOVER_COLOR = (255, 230, 140) 
KEY_CLICK_COLOR = (255, 255, 180) 
TEXT_COLOR = (255, 255, 255)      
PANEL_COLOR = (255, 200, 80)      
BORDER_COLOR = (255, 255, 255)    
HEX_COLOR = (200, 240, 255)       
SCANLINE_COLOR = (200, 230, 255)  

finalText = ""
isClicked = False
clickStartTime = 0
cooldownTime = 0.35

PINCH_THRESHOLD = 40      
PINCH_FRAMES = 6          
pinchCounter = 0
pinchCooldown = 0.4       
lastPinchTime = 0

smoothed_pos = {"8": None, "12": None}
SMOOTH_ALPHA = 0.6  

prev_frame_time = time.time()

class Button:
    def __init__(self, pos, text, size):
        self.pos = pos
        self.text = text
        self.size = size
        self.clicked = False
        self.lastPulse = 0.0

# Build button list
buttonList = []
standard_rows = keys[:-1]
special_row = keys[-1]

for i, row in enumerate(standard_rows):
    pos_y = BOARD_MARGIN_Y + i * (KEY_HEIGHT + KEY_GAP_Y)
    for j, key in enumerate(row):
        pos_x = BOARD_MARGIN_X + j * (key_width + KEY_GAP_X)
        buttonList.append(Button([pos_x, pos_y], key, size=[key_width, KEY_HEIGHT]))

special_row_y = BOARD_MARGIN_Y + len(standard_rows) * (KEY_HEIGHT + KEY_GAP_Y)
special_sizes = {
    "SPACE": key_width * 3 + KEY_GAP_X * 2,
    "BACKSPACE": key_width * 2 + KEY_GAP_X,
    "CLEAR": key_width * 2 + KEY_GAP_X
}
current_x = BOARD_MARGIN_X
for key in special_row:
    width = special_sizes.get(key, key_width)
    buttonList.append(Button([current_x, special_row_y], key, size=[width, KEY_HEIGHT]))
    current_x += width + KEY_GAP_X

def euclidean(a, b):
    return math.hypot(a[0]-b[0], a[1]-b[1])

def draw_hex_grid(img, spacing=60, radius=6, alpha=0.06, offset_move=0.0):
    overlay = img.copy()
    h, w = img.shape[:2]
    for y in range(0, h + spacing, spacing):
        for x in range(0, w + spacing, spacing):
            x_off = x + int((y/spacing % 2) * (spacing/2))
            cx = int((x_off + offset_move) % (w + spacing) - spacing)
            cy = y - spacing // 2
            cv2.circle(overlay, (cx, cy), radius, HEX_COLOR, -1)
    return cv2.addWeighted(overlay, alpha, img, 1 - alpha, 0)

def draw_scanlines(img, density=18, alpha=0.06, offset=0):
    overlay = img.copy()
    h, w = img.shape[:2]
    step = max(4, h // density)
    for y in range(offset % step, h, step):
        cv2.line(overlay, (0, y), (w, y), SCANLINE_COLOR, 1)
    return cv2.addWeighted(overlay, alpha, img, 1 - alpha, 0)

def draw_rotating_scanner(img, center, t, max_radius=120):
    overlay = img.copy()
    cx, cy = int(center[0]), int(center[1])
    angle = (t * 120) % 360

    for i in range(3):
        r = int(max_radius * (0.5 + i*0.25))
        start = int((angle + i*45) % 360)
        end = start + 60
        cv2.ellipse(overlay, (cx, cy), (r, r), 0, start, end, (255,255,255), 2)
   
    for a in range(0, 360, 60):
        theta = math.radians(a + (t*90)%360)
        x2 = int(cx + math.cos(theta) * max_radius)
        y2 = int(cy + math.sin(theta) * max_radius)
        cv2.line(overlay, (cx, cy), (x2, y2), (255,255,255), 1)
    return cv2.addWeighted(overlay, 0.25, img, 0.75, 0)

def draw_glow_rect(img, x, y, w, h, color, glow_size=6, alpha=0.12):
    overlay = img.copy()
    for g in range(glow_size, 0, -2):
        c = tuple(int(min(255, ch + 60*(g/glow_size))) for ch in color)
        cv2.rectangle(overlay, (x-g, y-g), (x+w+g, y+h+g), c, thickness=1)
    return cv2.addWeighted(overlay, alpha, img, 1 - alpha, 0)

def draw_gradient_key(key_overlay, x, y, w, h, base_color):
    for k in range(h):
        blend = 0.5 + (k / h) * 0.5  # 0.5 -> 1.0
        color = (
            int(base_color[0] * blend),
            int(base_color[1] * blend),
            int(base_color[2] * blend)
        )
        cv2.line(key_overlay, (x, y+k), (x+w, y+k), color, 1)

def drawAll(img, buttonList, t):
    h, w = img.shape[:2]

    img = draw_hex_grid(img, spacing=60, radius=6, alpha=0.04, offset_move=int(t*30))
    img = draw_scanlines(img, density=28, alpha=0.03, offset=int(t*6))

    keyboard_overlay = np.zeros_like(img)
    board_bottom = min(keyboard_bottom, h - 160)
    cv2.rectangle(keyboard_overlay, (BOARD_MARGIN_X, BOARD_MARGIN_Y),
                  (keyboard_right, board_bottom), PANEL_COLOR, cv2.FILLED)
    img = cv2.addWeighted(keyboard_overlay, 0.18, img, 0.82, 0)
    cv2.rectangle(img, (BOARD_MARGIN_X, BOARD_MARGIN_Y),
                  (keyboard_right, board_bottom), BORDER_COLOR, 2)

    for idx, button in enumerate(buttonList):
        x, y = button.pos
        w_k, h_k = button.size

        key_overlay = img.copy()
        pulse = 0.08 * (1.0 + math.sin(t*3 + idx*0.6))
        draw_gradient_key(key_overlay, x, y, w_k, h_k, KEY_COLOR)
        img = cv2.addWeighted(key_overlay, 0.5 + pulse, img, 0.5 - pulse, 0)

        img = draw_glow_rect(img, x, y, w_k, h_k, KEY_COLOR, glow_size=6, alpha=0.06)

        cv2.rectangle(img, (x, y), (x + w_k, y + h_k), BORDER_COLOR, 1)

        font_scale = 4 if w_k <= key_width + 5 else 2
        cv2.putText(img, button.text, (x + 15, y + int(h_k * 0.75)),
                    cv2.FONT_HERSHEY_PLAIN, font_scale, TEXT_COLOR, 2)

    return img

while True:
    success, img = cap.read()
    if not success:
        break
    img = cv2.flip(img, 1)
    t = time.time()

    hands, img = detector.findHands(img, flipType=False)  
    raw_hands = detector.findHands(img, flipType=False)  

    img = drawAll(img, buttonList, t)

    hand_center = None

    if hands:
        lmList = hands[0]['lmList']  
        p8 = (int(lmList[8][0]), int(lmList[8][1]))
        p12 = (int(lmList[12][0]), int(lmList[12][1]))

        for key, val in (("8", p8), ("12", p12)):
            if smoothed_pos[key] is None:
                smoothed_pos[key] = val
            else:
                sx, sy = smoothed_pos[key]
                nx = int(sx * SMOOTH_ALPHA + val[0] * (1 - SMOOTH_ALPHA))
                ny = int(sy * SMOOTH_ALPHA + val[1] * (1 - SMOOTH_ALPHA))
                smoothed_pos[key] = (nx, ny)
        s8 = smoothed_pos["8"]
        s12 = smoothed_pos["12"]

        hand_center = s8

        l = euclidean(s8, s12)

        if l < PINCH_THRESHOLD:
            pinchCounter += 1
        else:
            pinchCounter = 0

        if pinchCounter >= PINCH_FRAMES and (t - lastPinchTime) > pinchCooldown:
            for button in buttonList:
                x, y = button.pos
                w_k, h_k = button.size
                if x < s8[0] < x + w_k and y < s8[1] < y + h_k:
                    click_overlay = img.copy()
                    cv2.rectangle(click_overlay, (x, y), (x + w_k, y + h_k), KEY_CLICK_COLOR, cv2.FILLED)
                    img = cv2.addWeighted(click_overlay, 0.9, img, 0.1, 0)

                    if button.text == "SPACE":
                        finalText += " "
                        try:
                            keyboard.press(" ")
                            keyboard.release(" ")
                        except Exception:
                            pass
                    elif button.text == "BACKSPACE":
                        finalText = finalText[:-1]
                        try:
                            keyboard.press('\b'); keyboard.release('\b')
                        except Exception:
                            pass
                    elif button.text == "CLEAR":
                        finalText = ""
                    else:
                        finalText += button.text
                        try:
                            keyboard.press(button.text); keyboard.release(button.text)
                        except Exception:
                            pass

                    lastPinchTime = t
                    pinchCounter = 0
                    break  

        for button in buttonList:
            x, y = button.pos
            w_k, h_k = button.size
            if x < s8[0] < x + w_k and y < s8[1] < y + h_k:
                hover_overlay = img.copy()
                cv2.rectangle(hover_overlay, (x, y), (x + w_k, y + h_k), KEY_HOVER_COLOR, cv2.FILLED)
                alpha = 0.45 + 0.12 * math.sin(t * 6)
                img = cv2.addWeighted(hover_overlay, alpha, img, 1 - alpha, 0)
                img = draw_glow_rect(img, x, y, w_k, h_k, KEY_HOVER_COLOR, glow_size=8, alpha=0.08)
                break

        img = draw_rotating_scanner(img, s8, t, max_radius=110)

    text_field_overlay = img.copy()
    cv2.rectangle(text_field_overlay, (TEXT_FIELD_LEFT, int(text_field_top)),
                  (TEXT_FIELD_RIGHT, int(text_field_bottom)), (255, 180, 80), cv2.FILLED)
    img = cv2.addWeighted(text_field_overlay, 0.12, img, 0.88, 0)
    cv2.rectangle(img, (TEXT_FIELD_LEFT, int(text_field_top)),
                  (TEXT_FIELD_RIGHT, int(text_field_bottom)), BORDER_COLOR, 2)

    max_chars = max(10, (TEXT_FIELD_RIGHT - TEXT_FIELD_LEFT) // 25)
    displayed_text = finalText[-max_chars:]
    cv2.putText(img, displayed_text, (TEXT_FIELD_LEFT + 10, int(text_field_bottom) - 20),
                cv2.FONT_HERSHEY_PLAIN, 5, TEXT_COLOR, 5)

    instructions_overlay = img.copy()
    cv2.rectangle(instructions_overlay, (BOARD_MARGIN_X, 10), (BOARD_MARGIN_X + 340, 46), PANEL_COLOR, cv2.FILLED)
    cv2.rectangle(instructions_overlay, (frame_width - 340, 10), (frame_width - 30, 46), PANEL_COLOR, cv2.FILLED)
    img = cv2.addWeighted(instructions_overlay, 0.12, img, 0.88, 0)

    cv2.putText(img, "Virtual Keyboard — Jarvis HUD", (BOARD_MARGIN_X + 12, 36),
                cv2.FONT_HERSHEY_COMPLEX, 0.8, TEXT_COLOR, 1)
    cv2.putText(img, "Pinch to type", (frame_width - 240, 34),
                cv2.FONT_HERSHEY_PLAIN, 1.1, TEXT_COLOR, 1)

    cTime = time.time()
    fps = 1 / (cTime - prev_frame_time + 1e-5)
    prev_frame_time = cTime
    fps_overlay = img.copy()
    cv2.rectangle(fps_overlay, (frame_width - 150, frame_height - 50),
                  (frame_width - 30, frame_height - 15), PANEL_COLOR, cv2.FILLED)
    img = cv2.addWeighted(fps_overlay, 0.12, img, 0.88, 0)
    cv2.putText(img, f'FPS: {int(fps)}', (frame_width - 140, frame_height - 25),
                cv2.FONT_HERSHEY_PLAIN, 1, TEXT_COLOR, 1)

    cv2.imshow("Virtual Keyboard — Jarvis HUD (C1)", img)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()