import os
import cv2
import face_recognition
import numpy as np
import pandas as pd
import time

FACES_DIR = "faces"
LOG_FILE = "accuracy_log.csv"

def load_known_faces():
    known_encodings = []
    known_names = []
    if not os.path.exists(FACES_DIR):
        print(f"[Warning] '{FACES_DIR}' directory not found. Please create it and add enrolled faces.")
        return known_encodings, known_names
    
    for person_name in os.listdir(FACES_DIR):
        person_dir = os.path.join(FACES_DIR, person_name)
        if not os.path.isdir(person_dir):
            continue
        for img_name in os.listdir(person_dir):
            img_path = os.path.join(person_dir, img_name)
            image = face_recognition.load_image_file(img_path)
            encodings = face_recognition.face_encodings(image)
            if encodings:
                known_encodings.append(encodings[0])
                known_names.append(person_name)
    print(f"[Info] Loaded {len(known_encodings)} face encodings for {len(set(known_names))} individuals.")
    return known_encodings, known_names

def run_accuracy_test():
    known_encodings, known_names = load_known_faces()
    
    if not os.path.exists(LOG_FILE):
        df = pd.DataFrame(columns=["Trial_ID", "True_Identity", "Predicted_Identity", "Result_Type", "Confidence_Distance", "Timestamp"])
        df.to_csv(LOG_FILE, index=False)
    
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("[Error] Could not open laptop webcam.")
        return

    print("\n" + "="*50)
    print("FACE RECOGNITION ACCURACY TESTING UTILITY (Windows / Laptop Webcam)")
    print("="*50)
    print("Instructions during live feed:")
    print(" - Press 'k' to log trial as a KNOWN person match.")
    print(" - Press 'u' to log trial as an UNKNOWN person / impostor.")
    print(" - Press 'q' to quit and generate the accuracy summary report.\n")

    trial_count = len(pd.read_csv(LOG_FILE))

    while True:
        ret, frame = cap.read()
        if not ret:
            print("[Error] Failed to grab frame.")
            break

        small_frame = cv2.resize(frame, (0, 0), fx=0.5, fy=0.5)
        rgb_small_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)

        face_locations = face_recognition.face_locations(rgb_small_frame)
        face_encodings = face_recognition.face_encodings(rgb_small_frame, face_locations)

        current_predicted = "Unknown"
        min_distance = 1.0

        for (top, right, bottom, left), face_encoding in zip(face_locations, face_encodings):
            top *= 2; right *= 2; bottom *= 2; left *= 2

            if known_encodings:
                face_distances = face_recognition.face_distance(known_encodings, face_encoding)
                best_match_index = np.argmin(face_distances)
                min_distance = face_distances[best_match_index]

                tolerance = 0.50
                if min_distance <= tolerance:
                    current_predicted = known_names[best_match_index]
                else:
                    current_predicted = "Unknown"

            color = (0, 255, 0) if current_predicted != "Unknown" else (0, 0, 255)
            cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
            cv2.putText(frame, f"{current_predicted} ({min_distance:.2f})", (left, top - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)

        cv2.imshow("Accuracy Testing - Laptop Webcam (Press 'k', 'u', 'q')", frame)
        key = cv2.waitKey(1) & 0xFF

        if key == ord('q'):
            break
        elif key in [ord('k'), ord('u')]:
            trial_count += 1
            if key == ord('k'):
                true_id = input(f"\n[Trial {trial_count}] Enter TRUE identity name (known person): ").strip()
            else:
                true_id = "Unknown"

            if true_id != "Unknown" and current_predicted == true_id:
                res_type = "True Positive (TP)"
            elif true_id != "Unknown" and current_predicted != true_id and current_predicted == "Unknown":
                res_type = "False Negative (FN / False Reject)"
            elif true_id != "Unknown" and current_predicted != true_id and current_predicted != "Unknown":
                res_type = "False Positive (FP / Misclassification)"
            elif true_id == "Unknown" and current_predicted == "Unknown":
                res_type = "True Negative (TN)"
            else:
                res_type = "False Positive (FP / False Accept)"

            new_row = {
                "Trial_ID": trial_count,
                "True_Identity": true_id,
                "Predicted_Identity": current_predicted,
                "Result_Type": res_type,
                "Confidence_Distance": round(float(min_distance), 4),
                "Timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
            }

            df = pd.read_csv(LOG_FILE)
            df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
            df.to_csv(LOG_FILE, index=False)
            print(f"-> Logged Trial {trial_count}: True={true_id} | Pred={current_predicted} | Result={res_type} (Dist: {min_distance:.3f})\n")

    cap.release()
    cv2.destroyAllWindows()
    generate_report()

def generate_report():
    if not os.path.exists(LOG_FILE):
        print("[Info] No log file found to generate report.")
        return
    
    df = pd.read_csv(LOG_FILE)
    if len(df) == 0:
        print("[Info] Log file is empty.")
        return

    total = len(df)
    tp = len(df[df["Result_Type"].str.contains("True Positive")])
    tn = len(df[df["Result_Type"].str.contains("True Negative")])
    fn = len(df[df["Result_Type"].str.contains("False Negative")])
    fp = len(df[df["Result_Type"].str.contains("False Positive")])

    accuracy = (tp + tn) / total if total > 0 else 0
    far = fp / (fp + tn) if (fp + tn) > 0 else 0
    frr = fn / (tp + fn) if (tp + fn) > 0 else 0

    report_md = f"""# Face Recognition Door Lock - Accuracy Evaluation Report

## Summary Metrics Table

| Metric | Count / Percentage | Definition / Formula |
| :--- | :--- | :--- |
| **Total Trials** | {total} | Total test attempts logged |
| **True Positives (TP)** | {tp} | Known face correctly recognized |
| **True Negatives (TN)** | {tn} | Unknown face correctly rejected |
| **False Negatives (FN)** | {fn} | Known face incorrectly rejected (FRR component) |
| **False Positives (FP)** | {fp} | Unknown face or wrong person accepted (FAR component) |
| **Overall Accuracy** | **{accuracy * 100:.2f}%** | $(TP + TN) / \text{{Total}}$ |
| **False Acceptance Rate (FAR)** | **{far * 100:.2f}%** | $FP / (FP + TN)$ |
| **False Rejection Rate (FRR)** | **{frr * 100:.2f}%** | $FN / (TP + FN)$ |

Generated automatically from `accuracy_log.csv`.
"""
    with open("accuracy_report.md", "w") as f:
        f.write(report_md)
    print("[Info] Saved summary report to 'accuracy_report.md'.")

if __name__ == "__main__":
    run_accuracy_test()
