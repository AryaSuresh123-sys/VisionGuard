"""
Helmet Detection Module for Traffic Violation Detection System
Specialized helmet detection with high accuracy for Indian road conditions
Author: AI Traffic System
Version: 1.0.0
"""

import os
import sys
import cv2
import numpy as np
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
import logging
import traceback

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Try to import config, use defaults if not available
try:
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from config import HELMET_CONFIDENCE, LOW_END_SYSTEM, FRAME_RESIZE_FACTOR
except ImportError:
    HELMET_CONFIDENCE = 0.50
    LOW_END_SYSTEM = True
    FRAME_RESIZE_FACTOR = 0.75


@dataclass
class HelmetDetection:
    """Data class for helmet detection result"""
    bbox: Tuple[int, int, int, int]
    confidence: float
    has_helmet: bool
    rider_bbox: Tuple[int, int, int, int]
    
    def to_dict(self) -> Dict:
        return {
            'bbox': list(self.bbox),
            'confidence': round(self.confidence, 4),
            'has_helmet': self.has_helmet,
            'rider_bbox': list(self.rider_bbox)
        }


class HelmetViolationDetector:
    """
    Advanced helmet detection using computer vision techniques
    Optimized for real-time detection on low-end systems
    """
    
    def __init__(self, confidence_threshold: float = HELMET_CONFIDENCE):
        """Initialize helmet detector"""
        self.confidence_threshold = confidence_threshold
        self.face_cascade = None
        self._initialize_detectors()
        logger.info("HelmetViolationDetector initialized")
    
    def _initialize_detectors(self):
        """Initialize OpenCV Haar cascades for face detection"""
        try:
            cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
            if os.path.exists(cascade_path):
                self.face_cascade = cv2.CascadeClassifier(cascade_path)
                logger.info("Haar cascade loaded for head detection")
            else:
                logger.warning("Haar cascade not found, using fallback detection")
        except Exception as e:
            logger.error(f"Failed to initialize detectors: {str(e)}")
    
    def detect_helmet_violation(self, frame: np.ndarray, rider_bbox: Tuple[int, int, int, int]) -> HelmetDetection:
        """
        Detect if a rider is wearing a helmet
        Uses color and shape analysis for helmet detection
        """
        x1, y1, x2, y2 = rider_bbox
        
        # Ensure valid bbox
        h, w = frame.shape[:2]
        x1, y1 = max(0, x1), max(0, y1)
        x2, y2 = min(w, x2), min(h, y2)
        
        if x2 <= x1 or y2 <= y1:
            return HelmetDetection(
                bbox=(0, 0, 0, 0),
                confidence=0.0,
                has_helmet=True,  # Assume compliant if can't detect
                rider_bbox=rider_bbox
            )
        
        # Extract rider region
        rider_region = frame[y1:y2, x1:x2]
        if rider_region.size == 0:
            return HelmetDetection(
                bbox=(0, 0, 0, 0),
                confidence=0.0,
                has_helmet=True,
                rider_bbox=rider_bbox
            )
        
        # Define head region (upper 35% of rider)
        rider_height = y2 - y1
        rider_width = x2 - x1
        head_height = int(rider_height * 0.35)
        
        head_region = rider_region[:max(1, head_height), :]
        
        # Detect helmet using color analysis
        has_helmet, confidence = self._analyze_helmet_region(head_region)
        
        # Create helmet detection bbox
        helmet_bbox = (x1, y1, x1 + rider_width, y1 + head_height)
        
        return HelmetDetection(
            bbox=helmet_bbox,
            confidence=confidence,
            has_helmet=has_helmet,
            rider_bbox=rider_bbox
        )
    
    def _analyze_helmet_region(self, head_region: np.ndarray) -> Tuple[bool, float]:
        """
        Analyze head region for helmet presence
        Uses multiple techniques for robust detection
        """
        if head_region.size == 0:
            return True, 0.5
        
        confidence_scores = []
        
        # Method 1: Color histogram analysis
        color_score = self._color_analysis(head_region)
        confidence_scores.append(color_score)
        
        # Method 2: Edge density analysis
        edge_score = self._edge_analysis(head_region)
        confidence_scores.append(edge_score)
        
        # Method 3: Shape analysis
        shape_score = self._shape_analysis(head_region)
        confidence_scores.append(shape_score)
        
        # Method 4: Texture analysis
        texture_score = self._texture_analysis(head_region)
        confidence_scores.append(texture_score)
        
        # Combine scores (weighted average)
        weights = [0.3, 0.25, 0.25, 0.2]
        final_score = sum(s * w for s, w in zip(confidence_scores, weights))
        
        # Threshold for helmet detection
        has_helmet = final_score > 0.45
        
        return has_helmet, final_score
    
    def _color_analysis(self, region: np.ndarray) -> float:
        """Analyze color distribution for helmet detection"""
        try:
            if region.shape[2] != 3:
                return 0.5
            
            hsv = cv2.cvtColor(region, cv2.COLOR_BGR2HSV)
            
            # Common helmet colors: black, white, blue, red, yellow
            helmet_colors = [
                ((0, 0, 0), (180, 255, 50)),      # Black/Dark
                ((0, 0, 200), (180, 30, 255)),    # White/Bright
                ((100, 100, 100), (130, 255, 255)), # Blue
                ((0, 100, 100), (10, 255, 255)),   # Red
                ((20, 100, 100), (35, 255, 255)),  # Yellow
            ]
            
            total_pixels = region.shape[0] * region.shape[1]
            helmet_pixel_ratio = 0
            
            for lower, upper in helmet_colors:
                mask = cv2.inRange(hsv, np.array(lower), np.array(upper))
                helmet_pixel_ratio += cv2.countNonZero(mask) / total_pixels
            
            return min(helmet_pixel_ratio * 2, 1.0)
        except Exception:
            return 0.5
    
    def _edge_analysis(self, region: np.ndarray) -> float:
        """Analyze edge patterns for helmet shape detection"""
        try:
            if len(region.shape) == 3:
                gray = cv2.cvtColor(region, cv2.COLOR_BGR2GRAY)
            else:
                gray = region
            
            blurred = cv2.GaussianBlur(gray, (5, 5), 0)
            edges = cv2.Canny(blurred, 50, 150)
            
            edge_pixels = np.count_nonzero(edges)
            total_pixels = region.shape[0] * region.shape[1]
            
            edge_density = edge_pixels / total_pixels
            
            # Helmets typically have smooth, curved edges
            if 0.05 < edge_density < 0.25:
                return 0.7
            elif edge_density >= 0.25:
                return 0.4  # Too many edges might be hair
            else:
                return 0.5
        except Exception:
            return 0.5
    
    def _shape_analysis(self, region: np.ndarray) -> float:
        """Analyze shape of head region for helmet detection"""
        try:
            if len(region.shape) == 3:
                gray = cv2.cvtColor(region, cv2.COLOR_BGR2GRAY)
            else:
                gray = region
            
            _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            
            contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            if not contours:
                return 0.5
            
            largest_contour = max(contours, key=cv2.contourArea)
            area = cv2.contourArea(largest_contour)
            perimeter = cv2.arcLength(largest_contour, True)
            
            if perimeter == 0:
                return 0.5
            
            circularity = 4 * np.pi * area / (perimeter ** 2)
            
            # Helmets tend to be more circular/elliptical
            if circularity > 0.7:
                return 0.8
            elif circularity > 0.5:
                return 0.6
            else:
                return 0.4
        except Exception:
            return 0.5
    
    def _texture_analysis(self, region: np.ndarray) -> float:
        """Analyze texture for helmet material detection"""
        try:
            if len(region.shape) == 3:
                gray = cv2.cvtColor(region, cv2.COLOR_BGR2GRAY)
            else:
                gray = region
            
            grad_x = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
            grad_y = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
            
            magnitude = np.sqrt(grad_x**2 + grad_y**2)
            
            std_grad = np.std(magnitude)
            
            # Helmets typically have uniform texture (low std)
            texture_uniformity = 1 - min(std_grad / 100, 1)
            
            return texture_uniformity
        except Exception:
            return 0.5
    
    def batch_detect_helmets(self, frame: np.ndarray, rider_bboxes: List[Tuple]) -> List[HelmetDetection]:
        """Detect helmets for multiple riders"""
        results = []
        
        for bbox in rider_bboxes:
            detection = self.detect_helmet_violation(frame, bbox)
            results.append(detection)
        
        return results
    
    def visualize_detection(self, frame: np.ndarray, detection: HelmetDetection) -> np.ndarray:
        """Draw helmet detection result on frame"""
        annotated = frame.copy()
        
        rx1, ry1, rx2, ry2 = detection.rider_bbox
        rider_color = (0, 255, 0) if detection.has_helmet else (0, 0, 255)
        cv2.rectangle(annotated, (rx1, ry1), (rx2, ry2), rider_color, 2)
        
        hx1, hy1, hx2, hy2 = detection.bbox
        helmet_color = (0, 255, 0) if detection.has_helmet else (0, 0, 255)
        cv2.rectangle(annotated, (hx1, hy1), (hx2, hy2), helmet_color, 2)
        
        label = f"{'Helmet' if detection.has_helmet else 'No Helmet'} ({detection.confidence:.2f})"
        cv2.putText(annotated, label, (hx1, hy1 - 10), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, helmet_color, 2)
        
        return annotated


class LiveHelmetDetector:
    """
    Real-time helmet detection for live camera feed
    Optimized for performance on low-end systems
    """
    
    def __init__(self, confidence_threshold: float = HELMET_CONFIDENCE):
        """Initialize live helmet detector"""
        self.detector = HelmetViolationDetector(confidence_threshold)
        self.frame_count = 0
        self.detection_cache = {}
        self.cache_ttl = 5  # Cache detections for 5 frames
        logger.info("LiveHelmetDetector initialized")
    
    def process_frame(self, frame: np.ndarray, rider_detections: List[Dict]) -> Dict:
        """
        Process frame for helmet violations
        Returns detection results with caching for performance
        """
        self.frame_count += 1
        results = {
            'frame_id': self.frame_count,
            'detections': [],
            'violations_count': 0,
            'compliant_count': 0,
            'helmet_status': []
        }
        
        if not rider_detections:
            return results
        
        for rider in rider_detections:
            # Handle both dict and tuple formats
            if isinstance(rider, dict):
                bbox = tuple(rider.get('bbox', (0, 0, 0, 0)))
            else:
                bbox = rider
            
            if bbox == (0, 0, 0, 0):
                continue
            
            # Check cache
            cache_key = f"{bbox}_{self.frame_count // self.cache_ttl}"
            if cache_key in self.detection_cache:
                detection = self.detection_cache[cache_key]
            else:
                detection = self.detector.detect_helmet_violation(frame, bbox)
                self.detection_cache[cache_key] = detection
                
                # Clean old cache entries
                if len(self.detection_cache) > 100:
                    self._clean_cache()
            
            results['detections'].append(detection.to_dict())
            results['helmet_status'].append({
                'has_helmet': detection.has_helmet,
                'confidence': detection.confidence,
                'bbox': list(bbox)
            })
            
            if detection.has_helmet:
                results['compliant_count'] += 1
            else:
                results['violations_count'] += 1
        
        return results
    
    def _clean_cache(self):
        """Clean old cache entries"""
        current_window = self.frame_count // self.cache_ttl
        keys_to_remove = [k for k in self.detection_cache.keys() 
                        if not k.endswith(str(current_window))]
        for k in keys_to_remove:
            del self.detection_cache[k]
    
    def reset(self):
        """Reset detector state"""
        self.frame_count = 0
        self.detection_cache.clear()


if __name__ == "__main__":
    print("Helmet Detection Module")
    print("Use HelmetViolationDetector for single image analysis")
    print("Use LiveHelmetDetector for real-time video processing")
    
    # Quick test
    detector = HelmetViolationDetector()
    print(f"Helmet detector initialized: {detector.face_cascade is not None}")