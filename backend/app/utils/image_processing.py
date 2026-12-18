from pathlib import Path
from typing import Dict, Tuple
import cv2
import numpy as np


def load_cv_image(image_path: str) -> np.ndarray:
    path = Path(image_path)
    if not path.exists():
        raise FileNotFoundError(f"Image file not found at {image_path}")
    img = cv2.imread(str(path))
    if img is None:
        raise ValueError(f"OpenCV failed to decode image at {image_path}")
    return img


def preprocess_image(img: np.ndarray, target_size: Tuple[int, int] = (640, 480)) -> Dict:
    resized = cv2.resize(img, target_size, interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(resized, cv2.COLOR_BGR2HSV)

    # Quality & lighting diagnostics
    mean_brightness = float(np.mean(gray))
    contrast_std = float(np.std(gray))
    blur_laplacian = float(cv2.Laplacian(gray, cv2.CV_64F).var())

    # CLAHE contrast normalization for detection stability
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced_gray = clahe.apply(gray)

    quality_issues = []
    if mean_brightness < 45:
        quality_issues.append("low_illumination")
    elif mean_brightness > 225:
        quality_issues.append("overexposed_glare")
    if blur_laplacian < 35:
        quality_issues.append("motion_or_focus_blur")
    if contrast_std < 22:
        quality_issues.append("low_scene_contrast")

    return {
        "bgr": resized,
        "gray": gray,
        "enhanced_gray": enhanced_gray,
        "hsv": hsv,
        "mean_brightness": round(mean_brightness, 2),
        "contrast_std": round(contrast_std, 2),
        "sharpness_score": round(blur_laplacian, 2),
        "quality_issues": quality_issues,
    }
