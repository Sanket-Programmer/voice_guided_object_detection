from ultralytics import YOLO

model = YOLO("yolov8s.pt")  # auto-download
print(model.names)
print("YOLOv8s model downloaded successfully!")