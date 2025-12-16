"""
ai_model/model.py
High-Accuracy Inverter LCD Error Detection Model
Handles model loading, inference, and predictions
"""

import os
import json
import numpy as np
import cv2
from typing import Dict, Optional, Tuple, List
import tensorflow as tf
from tensorflow import keras

# Import utilities
from .utils import (
    preprocess_image_for_detection,
    preprocess_screen_for_ocr,
    extract_error_code_multi_engine,
    load_image,
    enhance_image_quality
)


class InverterErrorDetectionModel:
    """
    Main model class for inverter error detection
    Handles screen detection and error code extraction
    """
    
    def __init__(self, model_dir='ai_model/trained_models'):
        """
        Initialize the detection model
        
        Args:
            model_dir: Directory containing trained model files
        """
        self.model_dir = model_dir
        self.screen_detectors = []
        self.is_loaded = False
        
        # Configuration
        self.config = {
            'input_sizes': [(1024, 1024), (800, 800), (640, 640)],
            'screen_size': (512, 512),
            'detection_threshold': 0.85,
            'ensemble_weights': [0.4, 0.3, 0.3]
        }
        
        # Try to load models
        self.load_models()
    
    def load_models(self):
        """Load trained models from disk"""
        try:
            model_files = [
                'screen_detector_model_0.h5',
                'screen_detector_model_1.h5',
                'screen_detector_model_2.h5'
            ]
            
            for model_file in model_files:
                model_path = os.path.join(self.model_dir, model_file)
                
                if os.path.exists(model_path):
                    print(f"Loading model: {model_file}")
                    model = keras.models.load_model(model_path)
                    self.screen_detectors.append(model)
            
            if self.screen_detectors:
                self.is_loaded = True
                print(f"✓ Loaded {len(self.screen_detectors)} detection models")
            else:
                print("⚠ No trained models found. Using demo mode.")
                self.is_loaded = False
                
        except Exception as e:
            print(f"Error loading models: {e}")
            self.is_loaded = False
    
    def detect_screen_location(self, image: np.ndarray) -> Optional[Tuple[int, int, int, int, float]]:
        """
        Detect LCD screen location in image using ensemble models
        
        Args:
            image: Preprocessed image (normalized 0-1)
        
        Returns:
            Tuple of (x_min, y_min, x_max, y_max, confidence) or None
        """
        if not self.is_loaded or not self.screen_detectors:
            # Fallback: Use computer vision to detect screen
            return self._detect_screen_fallback(image)
        
        try:
            predictions = []
            img_input = np.expand_dims(image, axis=0)
            
            # Get predictions from all models
            for model in self.screen_detectors:
                pred = model.predict(img_input, verbose=0)[0]
                predictions.append(pred)
            
            # Ensemble: weighted average
            ensemble_pred = np.average(
                predictions, 
                axis=0, 
                weights=self.config['ensemble_weights'][:len(predictions)]
            )
            
            x_min, y_min, x_max, y_max, confidence = ensemble_pred
            
            # Check confidence threshold
            if confidence > self.config['detection_threshold']:
                h, w = image.shape[:2]
                return (
                    int(x_min * w),
                    int(y_min * h),
                    int(x_max * w),
                    int(y_max * h),
                    float(confidence)
                )
            
            return None
            
        except Exception as e:
            print(f"Error in screen detection: {e}")
            return self._detect_screen_fallback(image)
    
    def _detect_screen_fallback(self, image: np.ndarray) -> Optional[Tuple[int, int, int, int, float]]:
        """
        Fallback screen detection using computer vision
        Used when trained models are not available
        """
        try:
            # Convert to uint8 if needed
            if image.dtype == np.float32 or image.dtype == np.float64:
                img_uint8 = (image * 255).astype(np.uint8)
            else:
                img_uint8 = image
            
            # Convert to grayscale
            gray = cv2.cvtColor(img_uint8, cv2.COLOR_RGB2GRAY)
            
            # Apply edge detection
            edges = cv2.Canny(gray, 50, 150)
            
            # Morphological operations
            kernel = np.ones((5, 5), np.uint8)
            edges = cv2.dilate(edges, kernel, iterations=2)
            edges = cv2.erode(edges, kernel, iterations=1)
            
            # Find contours
            contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            if not contours:
                return None
            
            # Find largest rectangular contour
            max_area = 0
            best_rect = None
            
            for contour in contours:
                area = cv2.contourArea(contour)
                if area > max_area and area > 5000:  # Minimum area threshold
                    x, y, w, h = cv2.boundingRect(contour)
                    
                    # Check aspect ratio (LCD screens are usually landscape)
                    aspect_ratio = w / h if h > 0 else 0
                    
                    if 1.5 < aspect_ratio < 4.0:  # Typical LCD aspect ratio
                        max_area = area
                        best_rect = (x, y, x + w, y + h)
            
            if best_rect:
                x_min, y_min, x_max, y_max = best_rect
                confidence = 0.75  # Lower confidence for fallback
                return (x_min, y_min, x_max, y_max, confidence)
            
            return None
            
        except Exception as e:
            print(f"Error in fallback detection: {e}")
            return None
    
    def process_image_multi_scale(self, image_path: str) -> List[Dict]:
        """
        Process image at multiple scales for better accuracy
        
        Args:
            image_path: Path to input image
        
        Returns:
            List of detection results at different scales
        """
        results = []
        
        for size in self.config['input_sizes']:
            try:
                # Preprocess at this scale
                img, metadata = preprocess_image_for_detection(image_path, target_size=size)
                
                # Detect screen
                bbox_result = self.detect_screen_location(img)
                
                if bbox_result:
                    x_min, y_min, x_max, y_max, confidence = bbox_result
                    
                    # Crop screen region
                    img_uint8 = (img * 255).astype(np.uint8)
                    screen_crop = img_uint8[y_min:y_max, x_min:x_max]
                    
                    if screen_crop.size > 0:
                        # Resize to standard OCR size
                        screen_resized = cv2.resize(
                            screen_crop, 
                            self.config['screen_size'],
                            interpolation=cv2.INTER_LANCZOS4
                        )
                        
                        results.append({
                            'scale': size,
                            'confidence': confidence,
                            'bbox': (x_min, y_min, x_max, y_max),
                            'screen_image': screen_resized,
                            'metadata': metadata
                        })
                        
            except Exception as e:
                print(f"Error processing at scale {size}: {e}")
                continue
        
        return results
    
    def extract_error_code(self, screen_image: np.ndarray) -> Optional[str]:
        """
        Extract error code from cropped screen image
        
        Args:
            screen_image: Cropped LCD screen image
        
        Returns:
            Extracted error code string or None
        """
        try:
            # Preprocess screen for OCR
            preprocessed_screens = preprocess_screen_for_ocr(screen_image)
            
            # Try to extract error code using multiple OCR engines
            error_code = extract_error_code_multi_engine(preprocessed_screens)
            
            return error_code
            
        except Exception as e:
            print(f"Error in OCR extraction: {e}")
            return None
    
    def predict(self, image_path: str) -> Dict:
        """
        Main prediction function: detect screen and extract error code
        
        Args:
            image_path: Path to inverter image
        
        Returns:
            Dictionary with detection results
        """
        result = {
            'success': False,
            'image_path': image_path,
            'screen_detected': False,
            'error_code': None,
            'confidence': 0.0,
            'bbox': None,
            'message': ''
        }
        
        try:
            print(f"\n{'='*60}")
            print(f"Processing: {os.path.basename(image_path)}")
            print(f"{'='*60}")
            
            # Check if file exists
            if not os.path.exists(image_path):
                result['message'] = 'Image file not found'
                return result
            
            # Process at multiple scales
            print("Detecting LCD screen at multiple scales...")
            scale_results = self.process_image_multi_scale(image_path)
            
            if not scale_results:
                result['message'] = 'LCD screen not detected in image'
                return result
            
            result['screen_detected'] = True
            
            # Sort by confidence (best first)
            scale_results.sort(key=lambda x: x['confidence'], reverse=True)
            
            # Try to extract error code from each detection
            for i, scale_result in enumerate(scale_results):
                print(f"\nAttempt {i+1}: Scale {scale_result['scale']}, "
                      f"Confidence: {scale_result['confidence']:.3f}")
                
                screen_img = scale_result['screen_image']
                
                # Extract error code
                error_code = self.extract_error_code(screen_img)
                
                if error_code:
                    result['success'] = True
                    result['error_code'] = error_code
                    result['confidence'] = scale_result['confidence']
                    result['bbox'] = scale_result['bbox']
                    result['detection_scale'] = scale_result['scale']
                    result['message'] = 'Error code successfully detected'
                    
                    print(f"✓ Error code detected: {error_code}")
                    break
            
            if not result['success']:
                result['message'] = 'Screen detected but error code could not be extracted'
                print("✗ Could not extract error code from screen")
            
            return result
            
        except Exception as e:
            result['message'] = f'Error during prediction: {str(e)}'
            print(f"✗ Error: {str(e)}")
            import traceback
            traceback.print_exc()
            return result
    
    def batch_predict(self, image_paths: List[str]) -> List[Dict]:
        """
        Process multiple images in batch
        
        Args:
            image_paths: List of image file paths
        
        Returns:
            List of prediction results
        """
        results = []
        
        for image_path in image_paths:
            result = self.predict(image_path)
            results.append(result)
        
        return results


# ==========================
# Model Factory Functions
# ==========================

_model_instance = None

def get_model(model_dir='ai_model/trained_models') -> InverterErrorDetectionModel:
    """
    Get singleton instance of the model
    
    Args:
        model_dir: Directory containing trained models
    
    Returns:
        InverterErrorDetectionModel instance
    """
    global _model_instance
    
    if _model_instance is None:
        _model_instance = InverterErrorDetectionModel(model_dir)
    
    return _model_instance


def predict_error_from_image(image_path: str) -> Dict:
    """
    Convenience function for quick predictions
    
    Args:
        image_path: Path to inverter image
    
    Returns:
        Dictionary with prediction results
    """
    model = get_model()
    return model.predict(image_path)


# ==========================
# Testing and Debugging
# ==========================

def test_model(test_image_path: str):
    """
    Test model with a sample image
    
    Args:
        test_image_path: Path to test image
    """
    print("\n" + "="*60)
    print("TESTING INVERTER ERROR DETECTION MODEL")
    print("="*60 + "\n")
    
    model = get_model()
    result = model.predict(test_image_path)
    
    print("\n" + "="*60)
    print("RESULTS")
    print("="*60)
    print(json.dumps(result, indent=2))
    
    if result['success']:
        print(f"\n✓ SUCCESS")
        print(f"  Error Code: {result['error_code']}")
        print(f"  Confidence: {result['confidence']*100:.1f}%")
    else:
        print(f"\n✗ FAILED")
        print(f"  Reason: {result['message']}")


if __name__ == '__main__':
    import sys
    
    if len(sys.argv) > 1:
        test_image_path = sys.argv[1]
        test_model(test_image_path)
    else:
        print("Usage: python model.py <path_to_test_image>")