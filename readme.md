# Hand Mouse Control

![Python](https://img.shields.io/badge/Python-3.8%2B-blue)
![OpenCV](https://img.shields.io/badge/OpenCV-Computer%20Vision-green)
![MediaPipe](https://img.shields.io/badge/MediaPipe-Hand%20Tracking-orange)
![PyAutoGUI](https://img.shields.io/badge/PyAutoGUI-OS%20Control-lightgrey)

A real-time virtual mouse powered by webcam hand tracking. Control cursor movement, single and double clicks, page scrolling, and screenshots completely hands-free using OpenCV, MediaPipe, and PyAutoGUI.

---

## Features

- **Smooth Cursor Navigation:** Uses exponential moving average smoothing on the index fingertip for steady, responsive pointer movement across the screen.
- **Anti-Flinch Click Stabilization:** Anchors and briefly freezes the cursor upon pinching so natural hand recoil never pulls clicks off target.
- **Collision-Free Double Click:** Uses a **Lift-to-Arm** mechanism for Thumb + Middle pinch so curled resting fingers never trigger accidental double clicks or interfere with single clicks.
- **Hands-Free Scrolling:** Switch seamlessly into vertical scroll mode by raising all four fingers.
- **Accidental-Proof Screenshots:** Requires a closed fist with the thumb tucked held continuously for `0.85s` (with an on-screen countdown), preventing false captures when simply lowering your hand.
- **Live Visual HUD:** Displays hand landmarks, active click/scroll feedback, and screenshot hold progress directly on the mirrored webcam feed.

---

## Gesture Controls

| Gesture | Action | Notes |
| :--- | :--- | :--- |
| **Point with index finger** | Move cursor | Keep other fingers relaxed or curled |
| **Pinch Thumb + Index** | Single click | Anchors cursor to prevent click drift |
| **Lift middle finger, then pinch Thumb + Middle** | Double click | Keep index finger pointed up while pinching |
| **Raise all 4 fingers & move hand up** | Scroll up | Active when index tip is in upper 40% of frame |
| **Raise all 4 fingers & move hand down** | Scroll down | Active when index tip is in lower 40% of frame |
| **Closed fist (thumb tucked) held for 0.85s** | Take screenshot | Saves `screenshot_<timestamp>.png` in project folder |
| **Press `q`** | Quit application | Video preview window must be focused |

---

## Tech Stack

- **[OpenCV (`opencv-python`)](https://opencv.org/):** Webcam video capture, mirroring, and HUD rendering.
- **[MediaPipe (`mediapipe`)](https://developers.google.com/mediapipe):** 21-point real-time 3D hand landmark detection.
- **[PyAutoGUI (`pyautogui`)](https://pyautogui.readthedocs.io/):** Cross-platform OS mouse movement, clicks, scrolling, and screenshots.

---

## Getting Started

### Prerequisites

- Python `3.8` – `3.12`
- A working built-in or external webcam
- Good front-facing lighting for reliable landmark tracking

### Installation

1. Open a terminal in the project folder.
2. *(Optional)* Create and activate a virtual environment:
   ```bash
   python -m venv venv
   ```
   - **Windows:** `venv\Scripts\activate`
   - **macOS / Linux:** `source venv/bin/activate`

3. Install the required dependencies:
   ```bash
   pip install opencv-python mediapipe pyautogui
   ```

### Running the Project

```bash
python hand_mouse.py
```

A live mirrored window titled **`live video`** will open. Position your hand comfortably in view of the webcam to begin controlling the cursor. Press **`q`** at any time to exit cleanly.

---

## How It Works

Standard webcam mouse scripts often suffer from jittery pointers, clicks landing off-target, and conflicting gestures. This implementation solves those issues with four built-in safeguards:

1. **Hysteresis Pinch Detection:** Clicks engage when thumb-to-index distance drops below `0.055` and only reset after opening past `0.085`, eliminating rapid false double-firing from a single pinch.
2. **Anchor-and-Freeze Clicking:** The cursor locks to its last smoothed coordinate (`anchor_pos`) and pauses movement for `0.30s` (`freeze_duration`) after every click to absorb finger-release flinch.
3. **Lift-to-Arm Double Click:** Double click remains completely inactive while pointing with curled fingers. Lifting your middle finger open arms the gesture for `1.2s`, letting you pinch Thumb + Middle cleanly with an independent cooldown timer that never blocks single clicks.
4. **Thumb-Tucked Hold Verification:** Screenshots verify both closed fingers (`sum(fingers) == 0`) and a tucked thumb near the index knuckle continuously for `0.85s`, preventing accidental captures when relaxing your pointing finger.

---

## Configuration

All sensitivity and timing parameters are defined near the top of the script and can be adjusted to fit your screen size and camera distance:

| Parameter | Default | Description |
| :--- | :--- | :--- |
| `smoothing` | `0.25` | Cursor smoothing factor (`0.1` = steadier/slower, `0.5` = faster/more raw) |
| `click_cooldown` | `0.5` | Minimum seconds between single clicks |
| `double_click_cooldown` | `0.6` | Minimum seconds between double clicks |
| `freeze_duration` | `0.30` | Seconds the cursor stays locked after a click to absorb flinch |
| `fist_hold_required` | `0.85` | Continuous seconds a closed fist must be held to capture a screenshot |
| `screenshot_cooldown` | `2.0` | Minimum seconds between consecutive screenshots |

---

## Troubleshooting

- **Camera fails to open (`Cannot open camera`):** Close other apps using the webcam (Zoom, Teams, browser tabs), or change `cv2.VideoCapture(0)` to `cv2.VideoCapture(1)` if using an external camera.
- **Cursor stops at screen corners (`FailSafeException`):** PyAutoGUI's built-in failsafe aborts the script if the cursor hits a corner pixel `(0, 0)`. Move your hand slightly inward from the edges of the webcam frame.
- **Double click not triggering:** Ensure your middle finger lifts clearly open first (to arm the gesture) before touching it to your thumb while keeping your index finger raised.
- **`AttributeError: module 'mediapipe' has no attribute 'solutions'`:** Install a MediaPipe release that includes the legacy `solutions` API (e.g., `pip install mediapipe==0.10.14` on Python 3.8–3.12).
- **Lag or shaky tracking:** Sit in a well-lit environment with a clean background so MediaPipe maintains high tracking confidence.

---

## License

This project is open source and available under the MIT License.