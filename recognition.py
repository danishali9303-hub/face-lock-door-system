import cv2
import face_recognition
import requests
import time
import csv
import os
import threading
import queue
import subprocess
import numpy as np
from datetime import datetime

# --- 1. SYSTEM CONFIGURATION ---
ESP32_URL = "http://10.222.233.206"  # Update if your ESP32 OLED shows a different IP
LOG_FILE = "access_log.csv"
FACES_FOLDER = "faces"
INTRUDERS_FOLDER = "intruders"

TIME_SCALE_FACTOR = 480         # 1 real sec = 8 shift mins (60s = 8 hrs)
COOLDOWN_SECONDS = 30           # Per-person scan cooldown
INTRUDER_PHOTO_COOLDOWN = 45    # Anti-spam buffer for intruder mugshots
SLEEP_COOLDOWN = 60             # Auto power-saving sleep timer (seconds)
HOT_RELOAD_INTERVAL = 5         # Check faces/ folder every 5s for new enrollments

EMPLOYEE_ROLES = {
    "Danish": {"role": "Vault Manager / Senior Admin", "clearance": "LVL 3"},
    "Arnab":  {"role": "Operations Teller", "clearance": "LVL 1"},
    "Juned":  {"role": "Loan Officer", "clearance": "LVL 2"}
}

# --- 2. INITIALIZE DIRECTORIES & LOG FILE ---
os.makedirs(FACES_FOLDER, exist_ok=True)
os.makedirs(INTRUDERS_FOLDER, exist_ok=True)
if not os.path.exists(LOG_FILE):
    with open(LOG_FILE, 'w', newline='') as f:
        csv.writer(f).writerow(["Timestamp", "Name", "Action", "Role", "ShiftDurationSec"])

csv_lock = threading.Lock()
def log_access(name, action, role, duration="0"):
    with csv_lock:
        file_exists = os.path.exists(LOG_FILE) and os.path.getsize(LOG_FILE) > 0
        with open(LOG_FILE, 'a', newline='') as f:
            writer = csv.writer(f)
            if not file_exists:
                writer.writerow(["Timestamp", "Name", "Action", "Role", "ShiftDurationSec"])
            writer.writerow([datetime.now().strftime("%Y-%m-%d %H:%M:%S"), name, action, role, duration])
            
def get_time_greeting():
    hour = datetime.now().hour
    if hour < 12: return "Good Morning"
    elif hour < 17: return "Good Afternoon"
    return "Good Evening"

# --- 3. ZERO-LAG BACKGROUND THREADS (WINDOWS VOICE, ESP32, WEBHOOKS) ---
tts_queue = queue.Queue()
def _tts_worker():
    while True:
        text = tts_queue.get()
        if text is None:
            break
        try:
            safe_text = text.replace("'", "")
            cmd = f"Add-Type -AssemblyName System.Speech; (New-Object System.Speech.Synthesis.SpeechSynthesizer).Speak('{safe_text}')"
            subprocess.run(["powershell", "-NoProfile", "-Command", cmd],
                           creationflags=subprocess.CREATE_NO_WINDOW)
        except Exception:
            pass
        tts_queue.task_done()

threading.Thread(target=_tts_worker, daemon=True).start()

def speak_async(text):
    tts_queue.put(text)

def esp32_async(endpoint):
    def _req():
        try:
            requests.get(f"{ESP32_URL}/{endpoint}", timeout=1.2)
        except Exception:
            pass
    threading.Thread(target=_req, daemon=True).start()

def webhook_async(payload):
    def _post():
        try:
            requests.post("https://httpbin.org/post", json=payload, timeout=1.5)
        except Exception:
            pass
    threading.Thread(target=_post, daemon=True).start()

# --- 4. DYNAMIC FACE LOADER WITH LIVE HOT-RELOAD ---
known_face_encodings = []
known_face_names = []
loaded_file_signature = set()

def load_known_faces(force=False):
    global known_face_encodings, known_face_names, loaded_file_signature
    current_files = set()
    for root, _, files in os.walk(FACES_FOLDER):
        for f in files:
            if f.lower().endswith((".jpg", ".jpeg", ".png")):
                current_files.add(os.path.join(root, f))

    if not force and current_files == loaded_file_signature:
        return False

    new_encodings, new_names = [], []
    for filepath in sorted(current_files):
        person_name = os.path.basename(os.path.dirname(filepath))
        try:
            image = face_recognition.load_image_file(filepath)
            encs = face_recognition.face_encodings(image)
            if encs:
                new_encodings.append(encs[0])
                new_names.append(person_name)
        except Exception:
            pass

    known_face_encodings = new_encodings
    known_face_names = new_names
    loaded_file_signature = current_files
    print(f"[BIOMETRIC DB] Loaded {len(known_face_names)} encodings across {len(set(known_face_names))} profiles.")
    return True
    # --- 5. COMPUTER VISION & PALANTIR HUD HELPERS ---
def enhance_low_light(frame):
    """Auto-boosts dim classroom/lab lighting using CLAHE without washing out bright rooms."""
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    if np.mean(gray) < 85:
        lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
        enhanced = cv2.cvtColor(cv2.merge((clahe.apply(l), a, b)), cv2.COLOR_LAB2BGR)
        return enhanced, True
    return frame, False

def check_texture_sharpness(face_crop):
    """Layer 2 Anti-Spoofing: Checks Laplacian variance to catch blurry/flat screen replays."""
    if face_crop.size == 0:
        return True
    gray_crop = cv2.cvtColor(face_crop, cv2.COLOR_BGR2GRAY)
    return cv2.Laplacian(gray_crop, cv2.CV_64F).var() > 18.0

def draw_corner_brackets(img, left, top, right, bottom, color, thickness=2, length=24):
    """Draws sleek sci-fi corner target brackets around the detected face."""
    cv2.line(img, (left, top), (left + length, top), color, thickness)
    cv2.line(img, (left, top), (left, top + length), color, thickness)
    cv2.line(img, (right, top), (right - length, top), color, thickness)
    cv2.line(img, (right, top), (right, top + length), color, thickness)
    cv2.line(img, (left, bottom), (left + length, bottom), color, thickness)
    cv2.line(img, (left, bottom), (left, bottom - length), color, thickness)
    cv2.line(img, (right, bottom), (right - length, bottom), color, thickness)
    cv2.line(img, (right, bottom), (right, bottom - length), color, thickness)

def draw_facial_mesh(img, landmarks, color=(0, 242, 254)):
    """Draws glowing 68-point biometric landmark dots over the face."""
    for feature_points in landmarks.values():
        for (x, y) in feature_points:
            cv2.circle(img, (x * 4, y * 4), 2, color, -1)

def draw_hud_overlay(frame, fps, status_text, status_color, low_light, show_mesh, sleep_active):
    """Renders translucent cyber-banking header and footer bars."""
    h, w, _ = frame.shape
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (w, 46), (10, 15, 28), -1)
    cv2.rectangle(overlay, (0, h - 36), (w, h), (10, 15, 28), -1)
    cv2.addWeighted(overlay, 0.72, frame, 0.28, 0, frame)

    cv2.putText(frame, "APEX NATIONAL BANK | BLR-042 BIOMETRIC TERMINAL", (14, 29),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (254, 242, 0), 2)
    clock_str = datetime.now().strftime("%H:%M:%S IST")
    cv2.putText(frame, f"{clock_str} | {fps:.1f} FPS", (w - 220, 29),
                cv2.FONT_HERSHEY_SIMPLEX, 0.52, (226, 232, 240), 1)

    mode_tag = "SLEEP" if sleep_active else ("LOW-LIGHT BOOST" if low_light else "LIVE")
    cv2.putText(frame, f"STATUS: {status_text} [{mode_tag}]", (14, h - 12),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, status_color, 2)
    mesh_state = "ON" if show_mesh else "OFF"
    cv2.putText(frame, f"[M] Mesh:{mesh_state}  [S] Sleep  [R] Reload  [Q] Quit", (w - 375, h - 12),
                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (148, 163, 184), 1)

def save_forensic_mugshot(frame):
    """Stamps a CCTV forensic watermark onto the intruder photo before saving."""
    evidence = frame.copy()
    h, w, _ = evidence.shape
    cv2.rectangle(evidence, (0, h - 45), (w, h), (0, 0, 140), -1)
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S IST")
    cv2.putText(evidence, f"FORENSIC BREACH | BRANCH BLR-042 | {ts} | UNKNOWN SUBJECT",
                (12, h - 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2)
    filename = os.path.join(INTRUDERS_FOLDER, f"breach_{int(time.time())}.jpg")
    cv2.imwrite(filename, evidence)
    # --- 6. MAIN BIOMETRIC ENGINE LOOP (ZERO-LAG 4TH-FRAME AI CACHING) ---
load_known_faces(force=True)

person_last_seen = {}
active_sessions = {}
last_intruder_photo_time = 0
last_movement_time = time.time()
last_reload_check = time.time()
face_box_history = []

# Frame-skipping cache variables
frame_count = 0
cached_face_locations = []
cached_landmarks = []
cached_result = ("Unknown", 0.0, (0, 0, 255))
cached_is_live = True
cached_spoof_msg = ""

show_mesh = True
manual_sleep = False
scan_line_y = 0
scan_dir = 6
prev_frame_time = time.time()

video_capture = cv2.VideoCapture(0)
print("Apex Vault Biometric HUD v4.0 Online. Press [M] Mesh, [S] Sleep, [R] Reload, [Q] Quit.")

while True:
    ret, raw_frame = video_capture.read()
    if not ret:
        break

    current_time = time.time()
    fps = 1.0 / max(current_time - prev_frame_time, 0.001)
    prev_frame_time = current_time

    # Live Hot-Reload check for newly enrolled faces from Website Tab 5
    if current_time - last_reload_check > HOT_RELOAD_INTERVAL:
        last_reload_check = current_time
        if load_known_faces():
            speak_async("Biometric database updated.")

    # Auto or Manual Camera Sleep Mode
    sleep_active = manual_sleep or (current_time - last_movement_time > SLEEP_COOLDOWN)
    if sleep_active:
        time.sleep(0.9)

    # Auto Low-Light Enhancement
    frame, low_light_on = enhance_low_light(raw_frame)

    frame_count += 1
    run_ai = (frame_count % 4 == 0)

    if run_ai:
        small_frame = cv2.resize(frame, (0, 0), fx=0.25, fy=0.25)
        rgb_small_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)
        cached_face_locations = face_recognition.face_locations(rgb_small_frame)
        if show_mesh and len(cached_face_locations) == 1:
            cached_landmarks = face_recognition.face_landmarks(rgb_small_frame, cached_face_locations)
        else:
            cached_landmarks = []

    face_locations = cached_face_locations
    status_text = "PERIMETER ARMED"
    status_color = (52, 211, 153)

    if face_locations:
        last_movement_time = current_time
        manual_sleep = False

        # --- PROTOCOL 1: ANTI-TAILGATING (MULTI-FACE BLOCK) ---
        if len(face_locations) > 1:
            status_text = "TAILGATING ALERT: MULTIPLE FACES"
            status_color = (0, 0, 255)
            for (t, r, b, l) in face_locations:
                draw_corner_brackets(frame, l * 4, t * 4, r * 4, b * 4, (0, 0, 255), 3)
            cv2.putText(frame, "ACCESS DENIED: ONE PERSON AT A TIME", (30, 85),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 0, 255), 2)

            if current_time - person_last_seen.get("Tailgate", 0) > 10:
                person_last_seen["Tailgate"] = current_time
                speak_async("Tailgating alert. Multiple persons detected. Access denied.")
                log_access("MULTIPLE_PERSONS", "TAILGATING_ALERT", "Security Override", "0")
                esp32_async("deny")

            draw_hud_overlay(frame, fps, status_text, status_color, low_light_on, show_mesh, False)
            cv2.imshow('Apex Vault Biometric HUD v4.0', frame)
            if cv2.waitKey(1) & 0xFF == ord('q'): break
            continue

        # --- SINGLE FACE PROCESSING ---
        top, right, bottom, left = face_locations[0]
        t4, r4, b4, l4 = top * 4, right * 4, bottom * 4, left * 4

        if show_mesh and cached_landmarks:
            draw_facial_mesh(frame, cached_landmarks[0])

        # --- PROTOCOL 2: 2-LAYER ANTI-SPOOFING & OBSTRUCTED FACE CHECK ---
        if run_ai:
            face_area = (bottom - top) * (right - left)
            face_box_history.append(face_area)
            if len(face_box_history) > 8:
                face_box_history.pop(0)

            cached_is_live = True
            cached_spoof_msg = ""

            if len(face_box_history) == 8 and (max(face_box_history) - min(face_box_history)) < 2:
                cached_is_live = False
                cached_spoof_msg = "SPOOF BLOCKED: STATIC IMAGE"
            elif not check_texture_sharpness(frame[max(0, t4):b4, max(0, l4):r4]):
                cached_is_live = False
                cached_spoof_msg = "SPOOF BLOCKED: LOW TEXTURE"

            aspect_ratio = (bottom - top) / max(float(right - left), 1.0)
            if aspect_ratio < 0.78 or aspect_ratio > 1.85:
                cached_is_live = False
                cached_spoof_msg = "FACE OBSTRUCTED: REMOVE MASK"

        if not cached_is_live:
            status_text = cached_spoof_msg
            status_color = (0, 165, 255)
            draw_corner_brackets(frame, l4, t4, r4, b4, (0, 165, 255), 3)
            cv2.putText(frame, status_text, (l4, max(t4 - 12, 65)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 165, 255), 2)
            draw_hud_overlay(frame, fps, status_text, status_color, low_light_on, show_mesh, False)
            cv2.imshow('Apex Vault Biometric HUD v4.0', frame)
            if cv2.waitKey(1) & 0xFF == ord('q'): break
            continue

        # --- PROTOCOL 3: BIOMETRIC MATCHING + CONFIDENCE % ---
        if run_ai:
            encodings = face_recognition.face_encodings(rgb_small_frame, face_locations)
            name, confidence, box_color = "Unknown", 0.0, (0, 0, 255)
            if encodings and known_face_encodings:
                distances = face_recognition.face_distance(known_face_encodings, encodings[0])
                best_idx = int(np.argmin(distances))
                if distances[best_idx] <= 0.45:
                    name = known_face_names[best_idx]
                    confidence = max(0.0, min(99.9, (1.0 - distances[best_idx]) * 100 + 25))
                    box_color = (0, 255, 128)
            cached_result = (name, confidence, box_color)

        name, confidence, box_color = cached_result
        emp_info = EMPLOYEE_ROLES.get(name, {"role": "Level 1 - Standard", "clearance": "LVL 1"})
        role, clearance = emp_info["role"], emp_info["clearance"]

        # Animated Scanning Laser
        scan_line_y += scan_dir
        if scan_line_y > (b4 - t4) or scan_line_y < 0:
            scan_dir *= -1
            scan_line_y = max(0, min(scan_line_y, b4 - t4))
        cv2.line(frame, (l4 + 4, t4 + scan_line_y), (r4 - 4, t4 + scan_line_y), box_color, 1)

        if name != "Unknown":
            status_text = f"VERIFIED: {name.upper()} ({clearance})"
            status_color = (0, 255, 128)
            label = f"{name.upper()} | {confidence:.1f}% | {clearance}"

            if current_time - person_last_seen.get(name, 0) > COOLDOWN_SECONDS:
                person_last_seen[name] = current_time
                if name not in active_sessions:
                    active_sessions[name] = current_time
                    log_access(name, "CHECK-IN", role, "0")
                    speak_async(f"{get_time_greeting()}, {name}. Vault access granted.")
                    esp32_async("open")
                else:
                    real_sec = current_time - active_sessions.pop(name)
                    scaled_sec = int(real_sec * TIME_SCALE_FACTOR)
                    shift_str = f"{scaled_sec // 3600}h {(scaled_sec % 3600) // 60}m"
                    log_access(name, "CHECK-OUT", role, shift_str)
                    speak_async(f"Shift complete, {name}. Logged {shift_str}.")
                    esp32_async("open")
        else:
            status_text = "BREACH ALERT: UNKNOWN SUBJECT"
            status_color = (0, 0, 255)
            label = "UNIDENTIFIED SUBJECT | ACCESS DENIED"

            if current_time - person_last_seen.get("Unknown", 0) > COOLDOWN_SECONDS:
                person_last_seen["Unknown"] = current_time
                log_access("Unknown", "INTRUDER_ALERT", "Unassigned", "0")
                speak_async("Unrecognized face. Access denied. Security notified.")
                webhook_async({"event": "INTRUDER_BREACH", "branch": "BLR-042", "time": str(datetime.now())})
                esp32_async("deny")

            if current_time - last_intruder_photo_time > INTRUDER_PHOTO_COOLDOWN:
                last_intruder_photo_time = current_time
                save_forensic_mugshot(frame)

        draw_corner_brackets(frame, l4, t4, r4, b4, box_color, 2)
        cv2.putText(frame, label, (l4, max(t4 - 12, 65)), cv2.FONT_HERSHEY_SIMPLEX, 0.55, box_color, 2)

    draw_hud_overlay(frame, fps, status_text, status_color, low_light_on, show_mesh, sleep_active)
    cv2.imshow('Apex Vault Biometric HUD v4.0', frame)

    # --- LIVE DEMO HOTKEYS ---
    key = cv2.waitKey(1) & 0xFF
    if key == ord('q'):
        break
    elif key == ord('m'):
        show_mesh = not show_mesh
    elif key == ord('s'):
        manual_sleep = not manual_sleep
    elif key == ord('r'):
        load_known_faces(force=True)
        speak_async("Faces reloaded.")

video_capture.release()
cv2.destroyAllWindows()
tts_queue.put(None)
