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

SMOOTH_ALPHA = 0.75
smooth_dist = None

PINCH_THRESHOLD = 38
UNPINCH_THRESHOLD = 55
PINCH_COOLDOWN = 0.17

smoothed_pos = {"8": None, "12": None}
lastPinchTime = 0
prev_frame_time = time.time()

class Button:
    def __init__(self, pos, text, size):
        self.pos = pos
        self.text = text
        self.size = size

buttonList = []
standard_rows = keys[:-1]
special_row = keys[-1]

for i, row in enumerate(standard_rows):
    y = BOARD_MARGIN_Y + i * (KEY_HEIGHT + KEY_GAP_Y)
    for j, key in enumerate(row):
        x = BOARD_MARGIN_X + j * (key_width + KEY_GAP_X)
        buttonList.append(Button([x, y], key, size=[key_width, KEY_HEIGHT]))

special_row_y = BOARD_MARGIN_Y + len(standard_rows) * (KEY_HEIGHT + KEY_GAP_Y)
special_sizes = {
    "SPACE": key_width * 3 + KEY_GAP_X * 2,
    "BACKSPACE": key_width * 2 + KEY_GAP_X,
    "CLEAR": key_width * 2 + KEY_GAP_X
}
current_x = BOARD_MARGIN_X
for key in special_row:
    w = special_sizes.get(key, key_width)
    buttonList.append(Button([current_x, special_row_y], key, size=[w, KEY_HEIGHT]))
    current_x += w + KEY_GAP_X

def euclidean(a, b):
    return math.hypot(a[0]-b[0], a[1]-b[1])

def draw_hex_grid(img):
    ov = img.copy()
    h, w = img.shape[:2]
    spacing = 60
    for y in range(0, h + spacing, spacing):
        for x in range(0, w + spacing, spacing):
            x_off = x + int((y/spacing % 2) * (spacing/2))
            cx = int(x_off % (w + spacing) - spacing)
            cy = y - spacing // 2
            cv2.circle(ov, (cx, cy), 6, HEX_COLOR, -1)
    return cv2.addWeighted(ov, 0.04, img, 0.96, 0)

def draw_scanlines(img):
    ov = img.copy()
    h, w = img.shape[:2]
    step = max(4, h // 28)
    for y in range(0, h, step):
        cv2.line(ov, (0, y), (w, y), SCANLINE_COLOR, 1)
    return cv2.addWeighted(ov, 0.03, img, 0.97, 0)

def draw_glow(img, x, y, w, h, color):
    ov = img.copy()
    for g in range(6, 0, -2):
        c = tuple(min(255, ch + int(60 * (g / 6))) for ch in color)
        cv2.rectangle(ov, (x - g, y - g), (x + w + g, y + h + g), c, 1)
    return cv2.addWeighted(ov, 0.12, img, 0.88, 0)

def draw_gradient(img, x, y, w, h):
    ov = img.copy()
    for k in range(h):
        b = 0.5 + (k / h) * 0.5
        c = (int(KEY_COLOR[0] * b), int(KEY_COLOR[1] * b), int(KEY_COLOR[2] * b))
        cv2.line(ov, (x, y + k), (x + w, y + k), c, 1)
    return cv2.addWeighted(ov, 0.5, img, 0.5, 0)

def draw_interface(img):
    img = draw_hex_grid(img)
    img = draw_scanlines(img)
    ov = img.copy()
    bottom = min(keyboard_bottom, img.shape[0] - 160)
    cv2.rectangle(ov, (BOARD_MARGIN_X, BOARD_MARGIN_Y), (keyboard_right, bottom), PANEL_COLOR, cv2.FILLED)
    img = cv2.addWeighted(ov, 0.18, img, 0.82, 0)
    cv2.rectangle(img, (BOARD_MARGIN_X, BOARD_MARGIN_Y), (keyboard_right, bottom), BORDER_COLOR, 2)

    for b in buttonList:
        x, y = b.pos
        w, h = b.size
        img = draw_gradient(img, x, y, w, h)
        img = draw_glow(img, x, y, w, h, KEY_COLOR)
        cv2.rectangle(img, (x, y), (x + w, y + h), BORDER_COLOR, 1)
        fs = 4 if w <= key_width + 5 else 2
        cv2.putText(img, b.text, (x + 15, y + int(h * 0.72)), cv2.FONT_HERSHEY_PLAIN, fs, TEXT_COLOR, 2)

    return img

while True:
    ok, img = cap.read()
    if not ok:
        break

    img = cv2.flip(img, 1)
    t = time.time()

    hands, img = detector.findHands(img, flipType=False)
    img = draw_interface(img)

    if hands:
        lm = hands[0]["lmList"]
        p8 = (lm[8][0], lm[8][1])
        p12 = (lm[12][0], lm[12][1])

        for k, pt in (("8", p8), ("12", p12)):
            prev = smoothed_pos[k]
            if prev is None:
                smoothed_pos[k] = pt
            else:
                nx = int(prev[0] * SMOOTH_ALPHA + pt[0] * (1 - SMOOTH_ALPHA))
                ny = int(prev[1] * SMOOTH_ALPHA + pt[1] * (1 - SMOOTH_ALPHA))
                smoothed_pos[k] = (nx, ny)

        s8 = smoothed_pos["8"]
        s12 = smoothed_pos["12"]

        if s8 is not None and s12 is not None:
            raw_dist = euclidean(s8, s12)
            if smooth_dist is None:
                smooth_dist = raw_dist
            else:
                smooth_dist = smooth_dist * 0.70 + raw_dist * 0.30

            if smooth_dist < PINCH_THRESHOLD and (t - lastPinchTime) > PINCH_COOLDOWN:
                for b in buttonList:
                    x, y = b.pos
                    w, h = b.size
                    if x < s8[0] < x + w and y < s8[1] < y + h:
                        ov = img.copy()
                        cv2.rectangle(ov, (x, y), (x + w, y + h), KEY_CLICK_COLOR, cv2.FILLED)
                        img = cv2.addWeighted(ov, 0.9, img, 0.1, 0)

                        if b.text == "SPACE":
                            finalText += " "
                            try:
                                keyboard.press(" ")
                                keyboard.release(" ")
                            except:
                                pass
                        elif b.text == "BACKSPACE":
                            finalText = finalText[:-1]
                            try:
                                keyboard.press("\b")
                                keyboard.release("\b")
                            except:
                                pass
                        elif b.text == "CLEAR":
                            finalText = ""
                        else:
                            finalText += b.text
                            try:
                                keyboard.press(b.text)
                                keyboard.release(b.text)
                            except:
                                pass

                        lastPinchTime = t
                        break

            if smooth_dist is not None and smooth_dist > UNPINCH_THRESHOLD:
                lastPinchTime = 0

        if s8 is not None:
            for b in buttonList:
                x, y = b.pos
                w, h = b.size
                if x < s8[0] < x + w and y < s8[1] < y + h:
                    ov = img.copy()
                    cv2.rectangle(ov, (x, y), (x + w, y + h), KEY_HOVER_COLOR, cv2.FILLED)
                    alpha = 0.38 + 0.08 * math.sin(t * 4)
                    img = cv2.addWeighted(ov, alpha, img, 1 - alpha, 0)
                    img = draw_glow(img, x, y, w, h, KEY_HOVER_COLOR)
                    break

    tf = img.copy()
    cv2.rectangle(tf, (TEXT_FIELD_LEFT, int(text_field_top)), (TEXT_FIELD_RIGHT, int(text_field_bottom)),
                  (255, 180, 80), cv2.FILLED)
    img = cv2.addWeighted(tf, 0.12, img, 0.88, 0)
    cv2.rectangle(img, (TEXT_FIELD_LEFT, int(text_field_top)),
                  (TEXT_FIELD_RIGHT, int(text_field_bottom)), BORDER_COLOR, 2)

    max_chars = max(10, (TEXT_FIELD_RIGHT - TEXT_FIELD_LEFT) // 25)
    disp = finalText[-max_chars:]
    cv2.putText(img, disp, (TEXT_FIELD_LEFT + 10, int(text_field_bottom) - 20),
                cv2.FONT_HERSHEY_PLAIN, 5, TEXT_COLOR, 5)

    now = time.time()
    fps = 1 / (now - prev_frame_time + 1e-5)
    prev_frame_time = now
    fo = img.copy()
    cv2.rectangle(fo, (frame_width - 150, frame_height - 50),
                  (frame_width - 30, frame_height - 15), PANEL_COLOR, cv2.FILLED)
    img = cv2.addWeighted(fo, 0.12, img, 0.88, 0)
    cv2.putText(img, f"FPS: {int(fps)}", (frame_width - 140, frame_height - 25),
                cv2.FONT_HERSHEY_PLAIN, 1, TEXT_COLOR, 1)

    cv2.putText(img, "Virtual Keyboard - Jarvis HUD", (BOARD_MARGIN_X + 12, 36),
                cv2.FONT_HERSHEY_COMPLEX, 0.8, TEXT_COLOR, 1)
    cv2.putText(img, "Pinch to type", (frame_width - 240, 34),
                cv2.FONT_HERSHEY_PLAIN, 1.1, TEXT_COLOR, 1)

    cv2.imshow("Virtual Keyboard - Jarvis HUD", img)
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()
