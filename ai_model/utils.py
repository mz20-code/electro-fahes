"""
ai_model/utils.py
Helper functions for image preprocessing and error code extraction
"""

import cv2
import numpy as np
from PIL import Image
import pytesseract
import re
from typing import Tuple, List, Optional, Dict
from collections import Counter

try:
    import easyocr
    EASYOCR_AVAILABLE = True
except ImportError:
    EASYOCR_AVAILABLE = False
    print("⚠ EasyOCR not available. Install with: pip install easyocr")


# ==========================
# Image Loading Functions
# ==========================

def load_image(image_path: str) -> np.ndarray:
    """
    Load image from file with error handling
    
    Args:
        image_path: Path to image file
    
    Returns:
        Numpy array in RGB format
    """
    try:
        # Try OpenCV first (faster)
        img = cv2.imread(image_path)
        if img is not None:
            return cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        
        # Fallback to PIL
        img = Image.open(image_path)
        return np.array(img.convert('RGB'))
        
    except Exception as e:
        raise ValueError(f"Cannot load image {image_path}: {str(e)}")


# ==========================
# Image Enhancement Functions
# ==========================

def enhance_image_quality(image: np.ndarray) -> np.ndarray:
    """
    Enhance image quality for better detection
    Handles: poor lighting, shadows, blur, noise
    
    Args:
        image: Input RGB image
    
    Returns:
        Enhanced RGB image
    """
    # Denoise
    denoised = cv2.fastNlMeansDenoisingColored(image, None, 10, 10, 7, 21)
    
    # Enhance contrast using CLAHE
    lab = cv2.cvtColor(denoised, cv2.COLOR_RGB2LAB)
    l, a, b = cv2.split(lab)
    
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
    l = clahe.apply(l)
    
    enhanced = cv2.merge([l, a, b])
    enhanced = cv2.cvtColor(enhanced, cv2.COLOR_LAB2RGB)
    
    # Sharpen
    kernel = np.array([
        [-1, -1, -1],
        [-1,  9, -1],
        [-1, -1, -1]
    ])
    sharpened = cv2.filter2D(enhanced, -1, kernel)
    
    return np.clip(sharpened, 0, 255).astype(np.uint8)


def remove_reflections(image: np.ndarray) -> np.ndarray:
    """
    Remove LCD screen reflections and glare
    
    Args:
        image: Input RGB image
    
    Returns:
        Image with reflections removed
    """
    # Convert to HSV
    hsv = cv2.cvtColor(image, cv2.COLOR_RGB2HSV)
    h, s, v = cv2.split(hsv)
    
    # Detect bright spots (reflections)
    _, bright_mask = cv2.threshold(v, 200, 255, cv2.THRESH_BINARY)
    
    # Dilate mask slightly
    kernel = np.ones((5, 5), np.uint8)
    bright_mask = cv2.dilate(bright_mask, kernel, iterations=1)
    
    # Inpaint reflections
    result = cv2.inpaint(image, bright_mask, 5, cv2.INPAINT_TELEA)
    
    return result


def correct_rotation(image: np.ndarray) -> Tuple[np.ndarray, float]:
    """
    Detect and correct image rotation
    
    Args:
        image: Input RGB image
    
    Returns:
        Tuple of (rotated_image, rotation_angle)
    """
    gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
    
    # Edge detection
    edges = cv2.Canny(gray, 50, 150, apertureSize=3)
    
    # Hough line transform
    lines = cv2.HoughLinesP(edges, 1, np.pi/180, 100, minLineLength=100, maxLineGap=10)
    
    if lines is None:
        return image, 0.0
    
    # Calculate angles
    angles = []
    for line in lines:
        x1, y1, x2, y2 = line[0]
        angle = np.degrees(np.arctan2(y2 - y1, x2 - x1))
        angles.append(angle)
    
    if not angles:
        return image, 0.0
    
    # Get median angle
    median_angle = np.median(angles)
    
    # Normalize to [-45, 45] range
    while median_angle > 45:
        median_angle -= 90
    while median_angle < -45:
        median_angle += 90
    
    # Skip if angle too small
    if abs(median_angle) < 2:
        return image, 0.0
    
    # Rotate image
    h, w = image.shape[:2]
    center = (w // 2, h // 2)
    
    M = cv2.getRotationMatrix2D(center, median_angle, 1.0)
    
    # Calculate new dimensions
    cos = np.abs(M[0, 0])
    sin = np.abs(M[0, 1])
    new_w = int((h * sin) + (w * cos))
    new_h = int((h * cos) + (w * sin))
    
    M[0, 2] += (new_w / 2) - center[0]
    M[1, 2] += (new_h / 2) - center[1]
    
    rotated = cv2.warpAffine(image, M, (new_w, new_h),
                             flags=cv2.INTER_CUBIC,
                             borderMode=cv2.BORDER_REPLICATE)
    
    return rotated, median_angle


def correct_perspective(image: np.ndarray) -> np.ndarray:
    """
    Detect and correct perspective distortion
    Important for phone camera images taken at angles
    
    Args:
        image: Input RGB image
    
    Returns:
        Perspective-corrected image
    """
    gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
    
    # Edge detection
    edges = cv2.Canny(gray, 50, 150, apertureSize=3)
    
    # Morphological operations
    kernel = np.ones((5, 5), np.uint8)
    edges = cv2.dilate(edges, kernel, iterations=1)
    edges = cv2.erode(edges, kernel, iterations=1)
    
    # Find contours
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    if not contours:
        return image
    
    # Find largest quadrilateral
    max_area = 0
    best_contour = None
    
    for contour in contours:
        area = cv2.contourArea(contour)
        if area > max_area:
            peri = cv2.arcLength(contour, True)
            approx = cv2.approxPolyDP(contour, 0.02 * peri, True)
            
            if len(approx) == 4:
                max_area = area
                best_contour = approx
    
    if best_contour is not None and max_area > 1000:
        # Order corners
        corners = best_contour.reshape(4, 2)
        rect = order_points(corners)
        
        # Calculate dimensions
        (tl, tr, br, bl) = rect
        widthA = np.linalg.norm(br - bl)
        widthB = np.linalg.norm(tr - tl)
        maxWidth = max(int(widthA), int(widthB))
        
        heightA = np.linalg.norm(tr - br)
        heightB = np.linalg.norm(tl - bl)
        maxHeight = max(int(heightA), int(heightB))
        
        # Destination points
        dst = np.array([
            [0, 0],
            [maxWidth - 1, 0],
            [maxWidth - 1, maxHeight - 1],
            [0, maxHeight - 1]
        ], dtype=np.float32)
        
        # Apply perspective transform
        M = cv2.getPerspectiveTransform(rect.astype(np.float32), dst)
        warped = cv2.warpPerspective(image, M, (maxWidth, maxHeight))
        
        return warped
    
    return image


def order_points(pts: np.ndarray) -> np.ndarray:
    """
    Order points in clockwise order: top-left, top-right, bottom-right, bottom-left
    
    Args:
        pts: Array of 4 points
    
    Returns:
        Ordered array of points
    """
    rect = np.zeros((4, 2), dtype=np.float32)
    
    s = pts.sum(axis=1)
    diff = np.diff(pts, axis=1)
    
    rect[0] = pts[np.argmin(s)]      # Top-left
    rect[2] = pts[np.argmax(s)]      # Bottom-right
    rect[1] = pts[np.argmin(diff)]   # Top-right
    rect[3] = pts[np.argmax(diff)]   # Bottom-left
    
    return rect


def resize_with_aspect_ratio(image: np.ndarray, target_size: Tuple[int, int]) -> Tuple[np.ndarray, Dict]:
    """
    Resize image while maintaining aspect ratio with padding
    
    Args:
        image: Input image
        target_size: (height, width) tuple
    
    Returns:
        Tuple of (resized_image, metadata_dict)
    """
    h, w = image.shape[:2]
    target_h, target_w = target_size
    
    # Calculate scale
    scale = min(target_w / w, target_h / h)
    
    # New dimensions
    new_w = int(w * scale)
    new_h = int(h * scale)
    
    # Resize
    resized = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_LANCZOS4)
    
    # Create canvas with padding
    canvas = np.zeros((target_h, target_w, 3), dtype=image.dtype)
    
    # Calculate padding
    y_offset = (target_h - new_h) // 2
    x_offset = (target_w - new_w) // 2
    
    # Place image
    canvas[y_offset:y_offset+new_h, x_offset:x_offset+new_w] = resized
    
    metadata = {
        'original_size': (h, w),
        'new_size': (new_h, new_w),
        'target_size': target_size,
        'scale': scale,
        'offset': (x_offset, y_offset)
    }
    
    return canvas, metadata


# ==========================
# Main Preprocessing Pipeline
# ==========================

def preprocess_image_for_detection(image_path: str, target_size: Tuple[int, int] = (1024, 1024)) -> Tuple[np.ndarray, Dict]:
    """
    Complete preprocessing pipeline for screen detection
    
    Args:
        image_path: Path to input image
        target_size: Target size for detection
    
    Returns:
        Tuple of (preprocessed_image, metadata)
    """
    metadata = {'original_path': image_path}
    
    # Load image
    img = load_image(image_path)
    metadata['original_size'] = img.shape[:2]
    
    # Correct perspective
    img = correct_perspective(img)
    
    # Correct rotation
    img, rotation_angle = correct_rotation(img)
    metadata['rotation_angle'] = rotation_angle
    
    # Remove reflections
    img = remove_reflections(img)
    
    # Enhance quality
    img = enhance_image_quality(img)
    
    # Resize with aspect ratio
    img, resize_info = resize_with_aspect_ratio(img, target_size)
    metadata.update(resize_info)
    
    # Normalize to [0, 1]
    img_normalized = img.astype(np.float32) / 255.0
    
    return img_normalized, metadata


# ==========================
# OCR Preprocessing Functions
# ==========================

def preprocess_screen_for_ocr(screen_image: np.ndarray) -> List[np.ndarray]:
    """
    Create multiple preprocessing variations for OCR
    
    Args:
        screen_image: Cropped LCD screen image
    
    Returns:
        List of preprocessed image variations
    """
    variations = []
    
    # Convert to grayscale
    gray = cv2.cvtColor(screen_image, cv2.COLOR_RGB2GRAY)
    
    # Variation 1: Binary threshold (Otsu)
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    variations.append(binary)
    
    # Variation 2: Adaptive threshold (Gaussian)
    adaptive_gaussian = cv2.adaptiveThreshold(
        gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2
    )
    variations.append(adaptive_gaussian)
    
    # Variation 3: Adaptive threshold (Mean)
    adaptive_mean = cv2.adaptiveThreshold(
        gray, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 11, 2
    )
    variations.append(adaptive_mean)
    
    # Variation 4: Enhanced contrast
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(gray)
    _, enhanced_binary = cv2.threshold(enhanced, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    variations.append(enhanced_binary)
    
    # Variation 5: Inverted (white text on black background)
    inverted = cv2.bitwise_not(binary)
    variations.append(inverted)
    
    # Variation 6: Morphological operations
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
    morph = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)
    variations.append(morph)
    
    return variations


# ==========================
# OCR Functions
# ==========================

def extract_with_tesseract(image_variations: List[np.ndarray]) -> List[str]:
    """
    Extract text using Tesseract OCR with multiple image variations
    
    Args:
        image_variations: List of preprocessed images
    
    Returns:
        List of extracted text strings
    """
    results = []
    
    # Tesseract config optimized for error codes
    config = r'--oem 3 --psm 6 -c tessedit_char_whitelist=0123456789ABCDEFabcdefEerrorRrCodeFf-:'
    
    for img in image_variations:
        try:
            text = pytesseract.image_to_string(img, config=config)
            if text.strip():
                results.append(text.strip())
        except Exception as e:
            print(f"Tesseract error: {e}")
            continue
    
    return results


def extract_with_easyocr(screen_image: np.ndarray) -> List[str]:
    """
    Extract text using EasyOCR
    
    Args:
        screen_image: Screen image in RGB format
    
    Returns:
        List of extracted text strings
    """
    if not EASYOCR_AVAILABLE:
        return []
    
    results = []
    
    try:
        reader = easyocr.Reader(['en'], gpu=False)
        detections = reader.readtext(screen_image)
        
        for detection in detections:
            text = detection[1]
            confidence = detection[2]
            
            if confidence > 0.3:
                results.append(text.strip())
                
    except Exception as e:
        print(f"EasyOCR error: {e}")
    
    return results


def parse_error_codes_from_text(text: str) -> List[str]:
    """
    Parse error codes from text using regex patterns
    
    Args:
        text: Extracted text string
    
    Returns:
        List of potential error codes
    """
    codes = []
    
    # Comprehensive patterns for different inverter brands
    patterns = [
        r'[Ee]rr(?:or)?\s*[:=]?\s*(\d{1,4})',      # Error: 123, Err: 123
        r'[Ee](\d{2,4})',                           # E123, e123
        r'[Ff](\d{2,4})',                           # F123, f123
        r'[Cc]ode\s*[:=]?\s*(\d{1,4})',            # Code: 123
        r'ERR\s*(\d{2,4})',                         # ERR 123
        r'[Ee]-(\d{2})',                            # E-01
        r'Err\s*(\d{2,4})',                         # Err 123
        r'(?:^|\s)(\d{2,3})(?:\s|$)',              # Standalone numbers
    ]
    
    for pattern in patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        codes.extend(matches)
    
    return codes


def extract_error_code_multi_engine(image_variations: List[np.ndarray]) -> Optional[str]:
    """
    Extract error code using multiple OCR engines and voting
    
    Args:
        image_variations: List of preprocessed image variations
    
    Returns:
        Most likely error code or None
    """
    all_texts = []
    
    # Method 1: Tesseract with multiple variations
    tesseract_results = extract_with_tesseract(image_variations)
    all_texts.extend(tesseract_results)
    
    # Method 2: EasyOCR (on original RGB if available)
    if EASYOCR_AVAILABLE and len(image_variations) > 0:
        # Convert first variation back to RGB for EasyOCR
        rgb_image = cv2.cvtColor(image_variations[0], cv2.COLOR_GRAY2RGB)
        easyocr_results = extract_with_easyocr(rgb_image)
        all_texts.extend(easyocr_results)
    
    # Extract error codes from all texts
    all_codes = []
    for text in all_texts:
        codes = parse_error_codes_from_text(text)
        all_codes.extend(codes)
    
    if not all_codes:
        return None
    
    # Vote for most common code
    code_counts = Counter(all_codes)
    most_common_code, count = code_counts.most_common(1)[0]
    
    # Return only if we have confidence (appeared multiple times or only one result)
    if count >= 2 or len(all_codes) == 1:
        return most_common_code
    
    return None


# ==========================
# Utility Functions
# ==========================

def validate_error_code(code: str) -> bool:
    """
    Validate if extracted string is a valid error code format
    
    Args:
        code: Potential error code string
    
    Returns:
        True if valid format
    """
    if not code:
        return False
    
    # Check format: E123, F123, 123, E-01, etc.
    patterns = [
        r'^[EeFf]?\d{1,4}$',
        r'^[EeFf]-\d{2}$',
        r'^ERR\s*\d{2,4}$',
    ]
    
    for pattern in patterns:
        if re.match(pattern, code.strip()):
            return True
    
    return False


def normalize_error_code(code: str) -> str:
    """
    Normalize error code to standard format
    
    Args:
        code: Raw error code
    
    Returns:
        Normalized error code
    """
    code = code.strip().upper()
    
    # Remove common prefixes for normalization
    code = re.sub(r'^ERR\s*', '', code)
    code = re.sub(r'^ERROR\s*:?\s*', '', code)
    code = re.sub(r'^CODE\s*:?\s*', '', code)
    
    return code


if __name__ == '__main__':
    # Test utilities
    print("Image preprocessing utilities loaded successfully")
    print(f"EasyOCR available: {EASYOCR_AVAILABLE}")