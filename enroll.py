import os
import face_recognition
import pickle

FACES_DIR = "faces"
ENCODINGS_FILE = "encodings.pickle"

def encode_known_faces():
    known_encodings = []
    known_names = []

    if not os.path.exists(FACES_DIR):
        print(f"[Error] '{FACES_DIR}' folder not found. Please create it and add face folders.")
        return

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
                print(f"[Loaded] {person_name} -> {img_name}")
            else:
                print(f"[Warning] No face found in {img_path}")

    data = {"encodings": known_encodings, "names": known_names}
    with open(ENCODINGS_FILE, "wb") as f:
        pickle.dump(data, f)
    print(f"\n[Success] Successfully saved {len(known_encodings)} face encodings to '{ENCODINGS_FILE}'.")

if __name__ == "__main__":
    encode_known_faces()
