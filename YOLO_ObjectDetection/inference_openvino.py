import cv2
import numpy as np
import onnxruntime as ort
from supervision import BoxAnnotator, Detections

# Load model
sess = ort.InferenceSession("ov_model/yolo_world_s.xml", providers=["OpenVINOExecutionProvider"])
input_name = sess.get_inputs()[0].name

# Camera setup
cap = cv2.VideoCapture(0)
annotator = BoxAnnotator()

# Dummy prompts to simulate class labels (must match export)
prompt_labels = ["green cube", "yellow cube", "blue rectangular block"]

while True:
    ret, frame = cap.read()
    if not ret:
        break

    # Preprocess
    resized = cv2.resize(frame, (416, 416))
    img = resized[..., ::-1].astype("float32") / 255.0
    img = img.transpose(2, 0, 1)[None]

    # Run inference
    boxes, scores, labels = sess.run(None, {input_name: img})

    # Draw detections
    detections = Detections(
        xyxy=boxes,
        confidence=scores,
        class_id=labels.astype(int)
    )
    annotated = annotator.annotate(scene=frame.copy(), detections=detections,
                                   labels=[f"{prompt_labels[c]} {s:.2f}" for c, s in zip(labels, scores)])
    cv2.imshow("YOLO-World (OpenVINO)", annotated)
    if cv2.waitKey(1) == 27: break  # ESC to quit

cap.release()
cv2.destroyAllWindows()

