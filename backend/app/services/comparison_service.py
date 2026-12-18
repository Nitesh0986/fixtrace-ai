from typing import Any, Dict
import cv2
import numpy as np

from app.utils.image_processing import load_cv_image


def compare_before_after_images(
    before_path: str,
    after_path: str,
    before_detections: list,
    after_detections: list,
    expected_infrastructure: str,
) -> Dict[str, Any]:
    """
    Compare before and after road photographs using OpenCV:
    1. ORB feature matching + RANSAC homography perspective alignment when sufficient keypoints match.
    2. Structural similarity (SSIM) on aligned frames (or raw frames with explicit warning).
    3. HSV color histogram similarity.
    4. Object-level infrastructure comparison & condition delta.
    Never declares deterioration solely from low pixel similarity.
    """
    img_before = cv2.resize(load_cv_image(before_path), (640, 480), interpolation=cv2.INTER_AREA)
    img_after = cv2.resize(load_cv_image(after_path), (640, 480), interpolation=cv2.INTER_AREA)

    gray_b = cv2.cvtColor(img_before, cv2.COLOR_BGR2GRAY)
    gray_a = cv2.cvtColor(img_after, cv2.COLOR_BGR2GRAY)

    # 1. ORB feature matching + Homography alignment for viewpoint changes
    orb = cv2.ORB_create(nfeatures=600)
    kp_b, des_b = orb.detectAndCompute(gray_b, None)
    kp_a, des_a = orb.detectAndCompute(gray_a, None)

    viewpoint_match_ratio = 0.0
    inlier_count = 0
    alignment_method = "unaligned_fallback"
    aligned_gray_a = gray_a
    aligned_img_a = img_after

    if des_b is not None and des_a is not None and len(kp_b) >= 12 and len(kp_a) >= 12:
        bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
        matches = sorted(bf.match(des_b, des_a), key=lambda m: m.distance)
        good_matches = [m for m in matches if m.distance < 52]
        viewpoint_match_ratio = len(good_matches) / max(min(len(kp_b), len(kp_a)), 1)

        if len(good_matches) >= 12:
            src_pts = np.float32([kp_a[m.trainIdx].pt for m in good_matches]).reshape(-1, 1, 2)
            dst_pts = np.float32([kp_b[m.queryIdx].pt for m in good_matches]).reshape(-1, 1, 2)
            homography, mask = cv2.findHomography(src_pts, dst_pts, cv2.RANSAC, 5.0)
            if homography is not None and mask is not None:
                inlier_count = int(mask.sum())
                if inlier_count >= 10:
                    aligned_img_a = cv2.warpPerspective(img_after, homography, (640, 480))
                    aligned_gray_a = cv2.cvtColor(aligned_img_a, cv2.COLOR_BGR2GRAY)
                    alignment_method = "orb_ransac_homography"

    viewpoint_aligned = viewpoint_match_ratio >= 0.14 or inlier_count >= 10

    # 2. Structural similarity (SSIM luminance/contrast/structure)
    b_f = gray_b.astype(np.float64)
    a_f = aligned_gray_a.astype(np.float64)
    mu_b = cv2.GaussianBlur(b_f, (11, 11), 1.5)
    mu_a = cv2.GaussianBlur(a_f, (11, 11), 1.5)
    sigma_b2 = cv2.GaussianBlur(b_f * b_f, (11, 11), 1.5) - mu_b * mu_b
    sigma_a2 = cv2.GaussianBlur(a_f * a_f, (11, 11), 1.5) - mu_a * mu_a
    sigma_ba = cv2.GaussianBlur(b_f * a_f, (11, 11), 1.5) - mu_b * mu_a
    c1, c2 = 6.5025, 58.5225
    ssim_map = ((2 * mu_b * mu_a + c1) * (2 * sigma_ba + c2)) / (
        (mu_b * mu_b + mu_a * mu_a + c1) * (sigma_b2 + sigma_a2 + c2)
    )
    structural_similarity = float(np.clip(np.mean(ssim_map), 0.0, 1.0))

    # 3. Color distribution similarity (HSV Bhattacharyya)
    hsv_b = cv2.cvtColor(img_before, cv2.COLOR_BGR2HSV)
    hsv_a = cv2.cvtColor(aligned_img_a, cv2.COLOR_BGR2HSV)
    hist_b = cv2.calcHist([hsv_b], [0, 1], None, [30, 32], [0, 180, 0, 256])
    hist_a = cv2.calcHist([hsv_a], [0, 1], None, [30, 32], [0, 180, 0, 256])
    cv2.normalize(hist_b, hist_b, 0, 1, cv2.NORM_MINMAX)
    cv2.normalize(hist_a, hist_a, 0, 1, cv2.NORM_MINMAX)
    bhattacharyya_dist = float(cv2.compareHist(hist_b, hist_a, cv2.HISTCMP_BHATTACHARYYA))
    color_similarity = float(np.clip(1.0 - bhattacharyya_dist, 0.0, 1.0))

    # 4. Object-level infrastructure comparison
    def _matching_detections(dets):
        return [
            d
            for d in dets
            if d.get("object") == expected_infrastructure
            or (
                expected_infrastructure in ("speed_limit_sign", "warning_sign", "chevron_sign")
                and d.get("object") == "traffic_sign"
            )
        ]

    before_matches = _matching_detections(before_detections)
    after_matches = _matching_detections(after_detections)

    before_max_conf = max((d["confidence"] for d in before_matches), default=0.0)
    after_max_conf = max((d["confidence"] for d in after_matches), default=0.0)
    before_cond = before_matches[0].get("visible_condition", "unknown") if before_matches else "absent"
    after_cond = after_matches[0].get("visible_condition", "unknown") if after_matches else "absent"

    change_detected = (
        len(after_matches) > len(before_matches)
        or (after_max_conf - before_max_conf) >= 0.15
        or (before_cond != after_cond)
    )

    limitations = []
    if not viewpoint_aligned:
        limitations.append(
            "Camera viewpoint differs substantially between before and after photographs (homography alignment unavailable); pixel SSIM is NOT used to infer infrastructure condition."
        )
    elif alignment_method == "orb_ransac_homography":
        limitations.append(
            f"Frames aligned via ORB + RANSAC homography ({inlier_count} geometric inliers); minor parallax remains for roadside vertical objects."
        )
    limitations.append(
        "Weather, time-of-day, and vegetation differences affect raw pixel similarity; object-level detection and human review remain primary."
    )

    if len(before_matches) == 0 and len(after_matches) > 0:
        summary_text = (
            f"Expected infrastructure ({expected_infrastructure.replace('_', ' ')}) was absent in the before photograph "
            f"and newly localized in the after photograph (confidence {after_max_conf:.2f}, condition '{after_cond}')."
        )
    elif len(after_matches) > 0 and after_max_conf > before_max_conf:
        summary_text = (
            f"Infrastructure visibility improved from confidence {before_max_conf:.2f} ({before_cond}) "
            f"to {after_max_conf:.2f} ({after_cond})."
        )
    elif len(after_matches) == 0:
        summary_text = (
            f"Expected infrastructure ({expected_infrastructure.replace('_', ' ')}) could not be reliably localized in the after photograph."
        )
    else:
        summary_text = (
            f"Expected infrastructure localized in both frames (before: {before_cond}, after: {after_cond}). Human comparison recommended."
        )

    return {
        "viewpoint_aligned": viewpoint_aligned,
        "alignment_method": alignment_method,
        "homography_inliers": inlier_count,
        "viewpoint_match_ratio": round(viewpoint_match_ratio, 3),
        "structural_similarity": round(structural_similarity, 3),
        "color_similarity": round(color_similarity, 3),
        "before_target_count": len(before_matches),
        "after_target_count": len(after_matches),
        "before_max_confidence": round(before_max_conf, 3),
        "after_max_confidence": round(after_max_conf, 3),
        "before_condition": before_cond,
        "after_condition": after_cond,
        "change_detected": change_detected,
        "summary": summary_text,
        "limitations": limitations,
    }
