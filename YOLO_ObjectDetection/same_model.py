# save_model.py
from inference.models import YOLOWorld

model = YOLOWorld(model_id="yolo_world/s")  # Small model
model.set_classes(["green cube", "yellow cube", "blue rectangular block"])
model.save_onnx("yolo_world_s.onnx")

