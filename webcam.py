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
model = YOLO("best.pt")

device = "cuda" if torch.cuda.is_available() else "cpu"
model.to(device)

class_names = [
    'Early Blight','Healthy','Late Blight','Leaf Miner',
    'Leaf Mold','Mosaic Virus','Septoria',
    'Spider Mites','Yellow Leaf Curl Virus'
]

CONFIDENCE_THRESHOLD = 0.60

SERVER_URL = "http://esskay-012024.live/leaf1/insert.php"
last_sent_disease = ""

# ---------------- WEBCAM ----------------
cap = cv2.VideoCapture(0)

# ---------------- IMAGE ENHANCE ----------------
def enhance_image(frame):

    frame = cv2.resize(frame,(960,720))

    kernel = np.array([
        [0,-1,0],
        [-1,5,-1],
        [0,-1,0]
    ])

    frame = cv2.filter2D(frame,-1,kernel)

    return frame


# ---------------- GRAD CAM ----------------
class GradCAM:

    def __init__(self,model,target_layer):

        self.model = model
        self.gradients = None
        self.activations = None

        target_layer.register_forward_hook(self.save_activation)
        target_layer.register_backward_hook(self.save_gradient)

    def save_activation(self,module,input,output):

        self.activations = output

    def save_gradient(self,module,grad_input,grad_output):

        self.gradients = grad_output[0]

    def generate(self):

        grads = self.gradients.cpu().data.numpy()[0]
        acts = self.activations.cpu().data.numpy()[0]

        weights = np.mean(grads,axis=(1,2))

        cam = np.zeros(acts.shape[1:],dtype=np.float32)

        for i,w in enumerate(weights):

            cam += w * acts[i]

        cam = np.maximum(cam,0)

        cam = cv2.resize(cam,(960,720))

        cam = cam - np.min(cam)
        cam = cam / np.max(cam)

        return cam


# Target layer for GradCAM
target_layer = model.model.model[-2]

gradcam = GradCAM(model.model,target_layer)


# ---------------- SEND DATA ----------------
def send_to_server(disease,status,confidence):

    try:

        url = f"{SERVER_URL}?disease={disease}&status={status}&confidence={confidence}"

        r = requests.get(url,timeout=3)

        print("Server:",r.text)

    except:

        print("Server send failed")


print("Detection Started")

# ---------------- MAIN LOOP ----------------
while True:

    ret,frame = cap.read()

    if not ret:
        break

    frame = enhance_image(frame)

    img = frame.copy()

    img_tensor = torch.from_numpy(img).permute(2,0,1).float()/255.0
    img_tensor = img_tensor.unsqueeze(0).to(device)

    img_tensor.requires_grad = True

    results = model(img,conf=CONFIDENCE_THRESHOLD,verbose=False)

    detected_classes = []
    detected_diseases = set()

    for r in results:

        for box in r.boxes:

            cls = int(box.cls[0])
            conf = float(box.conf[0])

            detected_classes.append(cls)

            if cls != 1:
                detected_diseases.add(class_names[cls])

            x1,y1,x2,y2 = map(int,box.xyxy[0])

            label = f"{class_names[cls]} {conf:.2f}"

            cv2.rectangle(frame,(x1,y1),(x2,y2),(0,255,0),2)

            cv2.putText(frame,label,(x1,y1-5),
                        cv2.FONT_HERSHEY_SIMPLEX,0.6,(0,255,0),2)

    # -------- GRAD CAM --------
    try:

        score = img_tensor.mean()

        model.model.zero_grad()

        score.backward()

        cam = gradcam.generate()

        heatmap = cv2.applyColorMap(np.uint8(255*cam),cv2.COLORMAP_JET)

        heatmap = cv2.addWeighted(frame,0.6,heatmap,0.4,0)

        display = heatmap

    except:

        display = frame

    # -------- STATUS --------
    if detected_classes:

        if all(cls == 1 for cls in detected_classes):

            disease = "Healthy"

            if last_sent_disease != disease:
                send_to_server(disease,"Normal",1.0)
                last_sent_disease = disease

        else:

            disease_names = ", ".join(detected_diseases)

            if last_sent_disease != disease_names:

                send_to_server(disease_names,"Detected",0.8)

                last_sent_disease = disease_names


    cv2.imshow("Plant Disease Detection + GradCAM",display)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break


cap.release()
cv2.destroyAllWindows()