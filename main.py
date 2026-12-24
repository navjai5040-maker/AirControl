import cv2
import mediapipe as mp
import pyautogui
import time
import math

mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils
hands = mp_hands.Hands(
    max_num_hands=1,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.7,
)

cap = cv2.VideoCapture(0)
pyautogui.PAUSE = 0

# Independent timers so double-click can never block or delay single-click
click_cooldown = 0.5
double_click_cooldown = 0.6
freeze_duration = 0.30
last_click_time = 0.0
last_double_click_time = 0.0
freeze_until = 0.0

pinch_active = False
double_pinch_active = False
double_armed_until = 0.0
last_scroll_time = 0.0
anchor_pos = None

feedback_text = ""
feedback_until = 0.0

scroll_mode = False
screenshot_cooldown = 2.0
last_screenshot_time = 0.0

# Hold-to-screenshot state
fist_start_time = None
fist_hold_required = 0.85

smoothing = 0.25
smooth_x, smooth_y = None, None

screen_w, screen_h = pyautogui.size()
print("\n hand mouse control \n")

if not cap.isOpened():
    print("Cannot open camera")
    exit()

while True:
    ret, frame = cap.read()
    if not ret:
        print("Can't receive frame")
        break

    frame = cv2.flip(frame, 1)
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    result = hands.process(rgb)
    now = time.time()

    if result.multi_hand_landmarks:
        hand_landmarks = result.multi_hand_landmarks[0]
        mp_drawing.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)

        thumb_tip = hand_landmarks.landmark[4]
        index_tip = hand_landmarks.landmark[8]
        middle_tip = hand_landmarks.landmark[12]
        index_mcp = hand_landmarks.landmark[5]

        fingers = [
            1 if hand_landmarks.landmark[tip].y < hand_landmarks.landmark[tip - 2].y else 0
            for tip in [8, 12, 16, 20]
        ]

        # Check if thumb is tucked near index base (distinguishes fist from lowering index)
        thumb_tucked = math.hypot(thumb_tip.x - index_mcp.x, thumb_tip.y - index_mcp.y) < 0.12
        is_fist = (sum(fingers) == 0) and thumb_tucked

        dist = math.hypot(thumb_tip.x - index_tip.x, thumb_tip.y - index_tip.y)
        dist_double = math.hypot(thumb_tip.x - middle_tip.x, thumb_tip.y - middle_tip.y)

        raw_x = index_tip.x * screen_w
        raw_y = index_tip.y * screen_h
        if smooth_x is None:
            smooth_x, smooth_y = raw_x, raw_y
        else:
            smooth_x += (raw_x - smooth_x) * smoothing
            smooth_y += (raw_y - smooth_y) * smoothing

        scroll_mode = sum(fingers) == 4
        if scroll_mode:
            last_scroll_time = now
            double_armed_until = 0.0

        # 1. SINGLE CLICK (Thumb + Index) — 100% untouched, highest priority
        if dist < 0.055 and not scroll_mode and not is_fist:
            double_armed_until = 0.0
            if not pinch_active and (now - last_click_time) >= click_cooldown:
                pinch_active = True
                last_click_time = now
                freeze_until = now + freeze_duration

                if anchor_pos is None:
                    anchor_pos = (int(smooth_x), int(smooth_y))
                pyautogui.moveTo(anchor_pos[0], anchor_pos[1], duration=0)
                pyautogui.click()
                feedback_text = "Single click"
                feedback_until = now + 0.4
        elif dist > 0.085:
            pinch_active = False

        # 2. DOUBLE CLICK ARMING — only arms when middle finger is lifted open (ignores curled fingers)
        if (
            fingers[0] == 1
            and fingers[1] == 1
            and not scroll_mode
            and not is_fist
            and not pinch_active
            and (now - last_scroll_time) > 0.45
            and dist > 0.085
            and dist_double > 0.085
        ):
            double_armed_until = now + 1.2

        # 3. DOUBLE CLICK TRIGGER (Thumb + Middle while armed and index still pointing)
        if (
            now <= double_armed_until
            and dist_double < 0.055
            and dist > 0.080
            and fingers[0] == 1
            and not scroll_mode
            and not is_fist
            and not pinch_active
        ):
            if not double_pinch_active and (now - last_double_click_time) >= double_click_cooldown:
                double_pinch_active = True
                double_armed_until = 0.0
                last_double_click_time = now
                freeze_until = now + freeze_duration

                if anchor_pos is None:
                    anchor_pos = (int(smooth_x), int(smooth_y))
                pyautogui.moveTo(anchor_pos[0], anchor_pos[1], duration=0)
                pyautogui.doubleClick()
                feedback_text = "Double click"
                feedback_until = now + 0.5
        elif dist_double > 0.085:
            double_pinch_active = False

        # 4. CURSOR MOVEMENT — never locked by double_pinch_active
        is_frozen = pinch_active or (now < freeze_until)
        if not is_frozen and not scroll_mode and not is_fist:
            pyautogui.moveTo(int(smooth_x), int(smooth_y), duration=0)
            anchor_pos = (int(smooth_x), int(smooth_y))

        if now < feedback_until:
            color = (0, 200, 0) if feedback_text == "Double click" else (255, 0, 0)
            cv2.putText(frame, feedback_text, (10, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)

        # 5. SCROLL MODE (all 4 fingers up)
        if scroll_mode:
            if index_tip.y < 0.4:
                pyautogui.scroll(60)
                cv2.putText(frame, "Scroll up", (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 0, 0), 2)
            elif index_tip.y > 0.6:
                pyautogui.scroll(-60)
                cv2.putText(frame, "Scroll down", (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 0, 0), 2)

        # 6. SCREENSHOT (hold closed fist continuously for 0.85s)
        if is_fist and not pinch_active:
            if fist_start_time is None:
                fist_start_time = now
            held_for = now - fist_start_time

            cv2.putText(
                frame,
                f"Screenshot hold: {min(held_for, fist_hold_required):.1f}/{fist_hold_required:.1f}s",
                (10, 140),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 255),
                2,
            )

            if held_for >= fist_hold_required and (now - last_screenshot_time) > screenshot_cooldown:
                pyautogui.screenshot(f"screenshot_{int(now)}.png")
                cv2.putText(frame, "Screenshot taken", (10, 110), cv2.FONT_HERSHEY_COMPLEX, 1, (0, 0, 255), 2)
                last_screenshot_time = now
                fist_start_time = None
        else:
            fist_start_time = None

    else:
        fist_start_time = None
        pinch_active = False
        double_pinch_active = False
        double_armed_until = 0.0
        anchor_pos = None

    cv2.imshow("live video", frame)
    if cv2.waitKey(1) == ord('q'):
        break

hands.close()
cap.release()
cv2.destroyAllWindows()