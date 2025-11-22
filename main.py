import cv2
import time
import math
from cvzone.HandTrackingModule import HandDetector
from pynput.keyboard import Controller

cap = cv2.VideoCapture(0)
cap.set(3, 960)
cap.set(4, 540)

detector = HandDetector(detectionCon=0.7, maxHands=1)
keyboard = Controller()

keys = [
    ["Q","W","E","R","T","Y","U","I","O","P"],
    ["A","S","D","F","G","H","J","K","L",";"],
    ["Z","X","C","V","B","N","M",",",".","/"],
    ["SPACE","BACKSPACE","CLEAR"]
]

ret, sample = cap.read()
frame_width = sample.shape[1]
frame_height = sample.shape[0]

button_w = 95
button_h = 95
gap = 16

row_width = len(keys[0]) * button_w + (len(keys[0]) - 1) * gap
keyboard_left = (frame_width - row_width) // 2
keyboard_top = 50

class Button:
    def __init__(self, pos, size, text):
        self.pos = pos
        self.size = size
        self.text = text

buttonList = []

for i, row in enumerate(keys[:-1]):
    y = keyboard_top + i * (button_h + gap)
    for j, key in enumerate(row):
        x = keyboard_left + j * (button_w + gap)
        buttonList.append(Button([x, y], [button_w, button_h], key))

special_y = keyboard_top + 3 * (button_h + gap)

# FIXED: Correct width distribution
space_w = int(button_w * 3)
back_w = int(button_w * 2.2)
clear_w = int(button_w * 2.1)

row_total = space_w + back_w + clear_w + 2 * gap
sx = (frame_width - row_total) // 2

buttonList.append(Button([sx, special_y], [space_w, button_h], "SPACE"))
sx += space_w + gap
buttonList.append(Button([sx, special_y], [back_w, button_h], "BACKSPACE"))
sx += back_w + gap
buttonList.append(Button([sx, special_y], [clear_w, button_h], "CLEAR"))

KEY_BORDER = (255, 255, 255)
TEXT_COLOR = (255, 255, 255)
CURSOR_COLOR = (255, 255, 255)

HOVER_BORDER = (200, 200, 200)
CLICK_BORDER = (255, 255, 255)

PINCH_THRESHOLD = 38
UNPINCH_THRESHOLD = 56
PINCH_COOLDOWN = 0.20
SMOOTH_ALPHA = 0.75   # Faster + less lag than before

smooth_pos = {"8": None, "12": None}
smooth_dist = None
last_pinch = 0
finalText = ""
prev_t = time.time()

def distance(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])

# 100% transparent keys – only white borders and text
def draw_key(img, x, y, w, h, text):
    cv2.rectangle(img, (x, y), (x + w, y + h), KEY_BORDER, 3)
    cv2.putText(img, text, (x + 20, y + int(h * 0.65)),
                cv2.FONT_HERSHEY_SIMPLEX, 0.85, TEXT_COLOR, 2)
    return img

while True:
    ok, img = cap.read()
    img = cv2.flip(img, 1)

    hands, img = detector.findHands(img, flipType=False)

    # Draw transparent keys
    for b in buttonList:
        img = draw_key(img, b.pos[0], b.pos[1], b.size[0], b.size[1], b.text)

    s8 = None
    s12 = None

    if hands:
        lm = hands[0]["lmList"]
        p8 = (lm[8][0], lm[8][1])
        p12 = (lm[12][0], lm[12][1])

        for k, p in (("8", p8), ("12", p12)):
            prev = smooth_pos[k]
            if prev is None:
                smooth_pos[k] = p
            else:
                nx = int(prev[0] * SMOOTH_ALPHA + p[0] * (1 - SMOOTH_ALPHA))
                ny = int(prev[1] * SMOOTH_ALPHA + p[1] * (1 - SMOOTH_ALPHA))
                smooth_pos[k] = (nx, ny)

        s8 = smooth_pos["8"]
        s12 = smooth_pos["12"]

        if s8 and s12:
            raw = distance(s8, s12)
            if smooth_dist is None:
                smooth_dist = raw
            else:
                smooth_dist = smooth_dist * 0.70 + raw * 0.30

            t = time.time()

            # Pinch Detected
            if smooth_dist < PINCH_THRESHOLD and (t - last_pinch) > PINCH_COOLDOWN:
                for b in buttonList:
                    x, y = b.pos
                    w, h = b.size
                    if x < s8[0] < x + w and y < s8[1] < y + h:

                        # Click effect (border flash)
                        cv2.rectangle(img, (x, y), (x + w, y + h), CLICK_BORDER, 4)

                        if b.text == "SPACE":
                            finalText += " "
                            keyboard.press(" "); keyboard.release(" ")
                        elif b.text == "BACKSPACE":
                            finalText = finalText[:-1]
                            keyboard.press("\b"); keyboard.release("\b")
                        elif b.text == "CLEAR":
                            finalText = ""
                        else:
                            finalText += b.text
                            keyboard.press(b.text); keyboard.release(b.text)

                        last_pinch = t
                        break

            if smooth_dist > UNPINCH_THRESHOLD:
                last_pinch = 0

        # Hover highlight (very fast – no blending)
        if s8:
            for b in buttonList:
                x, y = b.pos
                w, h = b.size
                if x < s8[0] < x + w and y < s8[1] < y + h:
                    cv2.rectangle(img, (x, y), (x + w, y + h), HOVER_BORDER, 3)
                    break

            cv2.circle(img, s8, 10, CURSOR_COLOR, 2)
            cv2.circle(img, s8, 4, CURSOR_COLOR, -1)

    # Text Field
    tf_y1 = keyboard_top + 3 * (button_h + gap) + 140
    tf_y2 = tf_y1 + 70
    cv2.rectangle(img, (keyboard_left, tf_y1), (keyboard_left + row_width, tf_y2), (0, 0, 0), -1)
    cv2.rectangle(img, (keyboard_left, tf_y1), (keyboard_left + row_width, tf_y2), KEY_BORDER, 2)
    cv2.putText(img, finalText[-40:], (keyboard_left + 15, tf_y2 - 20),
                cv2.FONT_HERSHEY_SIMPLEX, 1.2, TEXT_COLOR, 3)

    now = time.time()
    fps = int(1 / (now - prev_t + 1e-6))
    prev_t = now
    cv2.putText(img, f"FPS: {fps}", (20, frame_height - 25), cv2.FONT_HERSHEY_SIMPLEX, 0.7, TEXT_COLOR, 2)

    cv2.imshow("Virtual Keyboard - Clean Transparent", img)
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()
