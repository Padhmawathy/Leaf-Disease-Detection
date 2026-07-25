import cv2
import torch
import time
import numpy as np
import requests
from ultralytics import YOLO
from ultralytics.nn.tasks import DetectionModel

# ---------------- SAFE LOAD ----------------
torch.serialization.add_safe_globals([DetectionModel])

# ---------------- LOAD MODEL ----------------
model = YOLO('best.pt')

class_names = [
    'Early Blight', 'Healthy', 'Late Blight', 'Leaf Miner',
    'Leaf Mold', 'Mosaic Virus', 'Septoria',
    'Spider Mites', 'Yellow Leaf Curl Virus'
]

colors = {
    0: (0, 255, 255),
    1: (0, 255, 0),
    2: (255, 0, 0),
    3: (255, 0, 255),
    4: (0, 165, 255),
    5: (255, 255, 0),
    6: (128, 0, 128),
    7: (0, 0, 255),
    8: (128, 128, 0)
}

CONFIDENCE_THRESHOLD = 0.60

# ---------------- SERVER API ----------------
SERVER_URL = "http://esskay-012024.live/leaf1/insert.php"

last_sent_disease = ""

# ---------------- IP CAMERA ----------------
IP_CAMERA_URL = "http://192.168.0.44/cam-hi.jpg"

def get_frame():
    try:
        r = requests.get(IP_CAMERA_URL, timeout=1)
        img = np.frombuffer(r.content, np.uint8)
        return cv2.imdecode(img, cv2.IMREAD_COLOR)
    except:
        return None

# ---------------- IMAGE ENHANCEMENT ----------------
def enhance_image(frame):
    frame = cv2.resize(frame, (960, 720), interpolation=cv2.INTER_CUBIC)

    kernel = np.array([
        [0,-1,0],
        [-1,5,-1],
        [0,-1,0]
    ])

    frame = cv2.filter2D(frame,-1,kernel)

    return frame


# ---------------- SEND DATA TO SERVER ----------------
def send_to_server(disease, status, confidence):

    try:

        url = f"{SERVER_URL}?disease={disease}&status={status}&confidence={confidence}"

        r = requests.get(url, timeout=3)

        print("📡 Server Response:", r.text)

    except:

        print("⚠️ Failed to send data")


print("✅ Detection Started | Press Q to Exit")


# ---------------- MAIN LOOP ----------------
while True:

    frame = get_frame()

    if frame is None:
        print("⚠️ Camera snapshot failed")
        time.sleep(1)
        continue

    frame = enhance_image(frame)

    results = model(frame, conf=CONFIDENCE_THRESHOLD, verbose=False)

    detected_classes = []
    detected_diseases = set()

    for r in results:

        for box in r.boxes:

            cls = int(box.cls[0])
            conf = float(box.conf[0])

            detected_classes.append(cls)

            if cls != 1:
                detected_diseases.add(class_names[cls])

            x1, y1, x2, y2 = map(int, box.xyxy[0])

            label = f"{class_names[cls]} {conf:.2f}"

            color = colors.get(cls, (255,255,255))

            cv2.rectangle(frame,(x1,y1),(x2,y2),color,2)

            cv2.putText(frame,label,(x1,y1-8),
                        cv2.FONT_HERSHEY_SIMPLEX,0.6,color,2)

    # ---------------- STATUS CHECK ----------------
    if detected_classes:

        if all(cls == 1 for cls in detected_classes):

            disease = "Healthy"

            print("✅ All Healthy")

            if last_sent_disease != disease:
                send_to_server(disease,"Normal",1.0)
                last_sent_disease = disease

        else:

            disease_names = ', '.join(detected_diseases)

            print(f"🚨 DISEASE: {disease_names}")

            if last_sent_disease != disease_names:

                # send first disease
                conf_value = 0.8

                send_to_server(disease_names,"Detected",conf_value)

                last_sent_disease = disease_names

    else:

        print("ℹ️ No detections")

    # ---------------- DISPLAY ----------------
    cv2.imshow("YOLO Plant Disease Detection", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

    time.sleep(0.5)

cv2.destroyAllWindows()

print("🛑 Program Ended")