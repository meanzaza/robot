# detect_and_send.py

import cv2
import zmq
import time
import torch
from ultralytics import YOLO

# ─────────── Load YOLO Model ───────────
device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
model = YOLO(r"C:\Users\panis\runs\detect\train3\weights\best.pt")  # Don't use map_location with Ultralytics YOLO
model.to(device)
model.eval()

# ─────────── Setup ZMQ Publisher ───────────
context = zmq.Context()
socket = context.socket(zmq.PUB)
socket.bind("tcp://*:5555")
time.sleep(1)  # Wait for subscriber to connect

# ─────────── OpenCV Camera ───────────
cap = cv2.VideoCapture(1)

# Mapping (optional): Ensure these match your custom class names
class_mapping = {
    "red": "move_to_red",
    "green": "move_to_green",
    "blue": "move_to_blue"
}

while True:
    ret, frame = cap.read()
    if not ret:
        break

    frame_resized = cv2.resize(frame, (640, 640))  # Smaller frame for faster inference
    results = model(frame_resized, conf=0.89)[0]

    detected_colors = set()

    for box in results.boxes:
        cls_id = int(box.cls.item())
        conf = float(box.conf.item())
        class_name = model.names[cls_id]

        # Draw bounding box and label
        xyxy = box.xyxy[0].cpu().numpy().astype(int)
        x1, y1, x2, y2 = xyxy
        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
        label = f"{class_name} {conf:.2f}"
        cv2.putText(frame, label, (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

        # Only send the first detected color (or avoid duplicates with set)
        if class_name in class_mapping and class_name not in detected_colors:
            print(f"🟢 Detected: {class_name.upper()} ({conf:.2f})")
            socket.send_string(class_mapping[class_name])
            detected_colors.add(class_name)

    # Display the frame
    cv2.imshow("YOLO Detection", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

    time.sleep(0.5)  # Optional delay to reduce message spam

cap.release()
cv2.destroyAllWindows()
