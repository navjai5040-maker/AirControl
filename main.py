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

click_times = []
click_cooldown = 0.5
freeze_duration = 0.30
last_click_time = 0.0
freeze_until = 0.0
pinch_active = False
anchor_pos = None

scroll_mode = False
screenshot_cooldown = 2.0
last_screenshot_time = 0.0

# Hold-to-screenshot state (prevents accidental triggers when lowering index finger)
fist_start_time = None
fist_hold_required = 0.85  # Seconds you must hold a closed fist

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
        index_mcp = hand_landmarks.landmark[5]

        fingers = [
            1 if hand_landmarks.landmark[tip].y < hand_landmarks.landmark[tip - 2].y else 0
            for tip in [8, 12, 16, 20]
        ]

        # Check if thumb is tucked near index base (helps distinguish a fist from lowering index)
        thumb_tucked = math.hypot(thumb_tip.x - index_mcp.x, thumb_tip.y - index_mcp.y) < 0.12
        is_fist = (sum(fingers) == 0) and thumb_tucked

        dist = math.hypot(thumb_tip.x - index_tip.x, thumb_tip.y - index_tip.y)

        raw_x = index_tip.x * screen_w
        raw_y = index_tip.y * screen_h
        if smooth_x is None:
            smooth_x, smooth_y = raw_x, raw_y
        else:
            smooth_x += (raw_x - smooth_x) * smoothing
            smooth_y += (raw_y - smooth_y) * smoothing

        scroll_mode = sum(fingers) == 4

        # Pinch-to-click with anchor + freeze (prevents flinching off target)
        if dist < 0.055 and not scroll_mode and not is_fist:
            if not pinch_active and (now - last_click_time) >= click_cooldown:
                pinch_active = True
                last_click_time = now
                freeze_until = now + freeze_duration

                if anchor_pos is None:
                    anchor_pos = (int(smooth_x), int(smooth_y))
                pyautogui.moveTo(anchor_pos[0], anchor_pos[1], duration=0)

                click_times.append(now)
                if len(click_times) >= 2 and (click_times[-1] - click_times[-2]) < 0.4:
                    pyautogui.doubleClick()
                    cv2.putText(frame, "Double click", (10, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 0, 0), 2)
                    click_times = []
                else:
                    pyautogui.click()
                    cv2.putText(frame, "Single click", (10, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 0, 0), 2)
        elif dist > 0.085:
            pinch_active = False
            anchor_pos = None

        # Move cursor only when not frozen or gesturing
        is_frozen = pinch_active or (now < freeze_until)
        if not is_frozen and not scroll_mode and not is_fist:
            pyautogui.moveTo(int(smooth_x), int(smooth_y), duration=0)
            anchor_pos = (int(smooth_x), int(smooth_y))

        # Scroll mode (all 4 fingers up)
        if scroll_mode:
            if index_tip.y < 0.4:
                pyautogui.scroll(60)
                cv2.putText(frame, "Scroll up", (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 0, 0), 2)
            elif index_tip.y > 0.6:
                pyautogui.scroll(-60)
                cv2.putText(frame, "Scroll down", (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 0, 0), 2)

        # Screenshot: must hold a closed fist continuously
        if is_fist and not pinch_active:
            if fist_start_time is None:
                fist_start_time = now
            held_for = now - fist_start_time

            # Optional visual feedback so you know it's charging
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

    cv2.imshow("live video", frame)
    if cv2.waitKey(1) == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()