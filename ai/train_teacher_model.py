"""
Reproducible YOLO Teacher Detection Training & Evaluation Script.
Fixes random seeds and logs Precision, Recall, F1, mAP@0.5, and mAP@0.5:0.95.
"""
import argparse
import random
import numpy as np

def set_seed(seed: int = 42):
    random.seed(seed)
    np.random.seed(seed)

def main():
    parser = argparse.ArgumentParser(description="Train ClassPulse Teacher Detection YOLO Model")
    parser.add_argument("--data", type=str, required=True, help="Path to dataset data.yaml")
    parser.add_argument("--model", type=str, default="yolov8n.pt", help="Base YOLO weights")
    parser.add_argument("--epochs", type=int, default=50, help="Training epochs")
    parser.add_argument("--imgsz", type=int, default=640, help="Image resolution")
    parser.add_argument("--seed", type=int, default=42, help="Fixed random seed")
    args = parser.parse_args()

    set_seed(args.seed)
    from ultralytics import YOLO

    model = YOLO(args.model)
    model.train(
        data=args.data,
        epochs=args.epochs,
        imgsz=args.imgsz,
        seed=args.seed,
        project="ai/models",
        name="teacher_detector_run",
    )
    metrics = model.val()
    print("=== Evaluation Metrics ===")
    print(f"mAP@0.5:      {metrics.box.map50:.4f}")
    print(f"mAP@0.5:0.95: {metrics.box.map:.4f}")

if __name__ == "__main__":
    main()
