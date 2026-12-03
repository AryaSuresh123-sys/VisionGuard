"""
Main Detector Module for Traffic Violation Detection System
Implements YOLO11-based object detection for vehicles, persons, helmets, and number plates
Author: AI Traffic System
Version: 1.0.0
"""

import os
import sys
import time
import numpy as np
import cv2
from typing import List, Dict, Tuple, Optional, Any
from dataclasses import dataclass
from collections import defaultdict
import json
import logging
import traceback

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Import YOLO with fallback
YOLO = None
try:
    from ultralytics import YOLO
    logger.info("Ultralytics YOLO loaded successfully")
except ImportError as e:
    logger.error(f"Ultralytics YOLO not installed. Please install with: pip install ultralytics")
    logger.error(f"Error: {str(e)}")

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    from config import (
        DETECTION_CONFIDENCE, NMS_THRESHOLD, HELMET_CONFIDENCE, PLATE_CONFIDENCE,
        LOW_END_SYSTEM, FRAME_RESIZE_FACTOR, VIDEO_FRAME_SKIP, VIOLATION_TYPES,
        VEHICLE_MODEL_PATH, HELMET_MODEL_PATH, PLATE_MODEL_PATH
    )
except ImportError:
    # Fallback defaults
    DETECTION_CONFIDENCE = 0.45
    NMS_THRESHOLD = 0.50
    HELMET_CONFIDENCE = 0.50
    PLATE_CONFIDENCE = 0.60
    LOW_END_SYSTEM = True
    FRAME_RESIZE_FACTOR = 0.75
    VIDEO_FRAME_SKIP = 5
    VIOLATION_TYPES = {
        'NO_HELMET': {'code': 'VH001', 'description': 'Not wearing helmet'},
        'TRIPLE_RIDING': {'code': 'VH002', 'description': 'More than two persons on two-wheeler'},
    }


@dataclass
class Detection:
    """Data class for storing detection results"""
    class_id: int
    class_name: str
    confidence: float
    bbox: Tuple[int, int, int, int]  # x1, y1, x2, y2
    mask: Optional[np.ndarray] = None
    
    @property
    def width(self) -> int:
        return self.bbox[2] - self.bbox[0]
    
    @property
    def height(self) -> int:
        return self.bbox[3] - self.bbox[1]
    
    @property
    def center(self) -> Tuple[int, int]:
        return ((self.bbox[0] + self.bbox[2]) // 2, (self.bbox[1] + self.bbox[3]) // 2)
    
    @property
    def area(self) -> int:
        return self.width * self.height
    
    def to_dict(self) -> Dict:
        return {
            'class_id': self.class_id,
            'class_name': self.class_name,
            'confidence': round(self.confidence, 4),
            'bbox': list(self.bbox),
            'width': self.width,
            'height': self.height,
            'center': self.center
        }


@dataclass
class VehicleDetection:
    """Data class for vehicle detection with riders"""
    vehicle: Detection
    riders: List[Detection]
    helmets: List[Detection]
    number_plate: Optional[Detection]
    violation: Optional[str] = None
    plate_text: Optional[str] = None
    
    def to_dict(self) -> Dict:
        return {
            'vehicle': self.vehicle.to_dict(),
            'riders': [r.to_dict() for r in self.riders],
            'helmets': [h.to_dict() for h in self.helmets],
            'number_plate': self.number_plate.to_dict() if self.number_plate else None,
            'violation': self.violation,
            'plate_text': self.plate_text
        }


class BaseDetector:
    """Base class for all detectors with shared functionality"""
    
    def __init__(self, model_name: str = 'yolo11n.pt', confidence: float = DETECTION_CONFIDENCE):
        self.model_name = model_name
        self.confidence = confidence
        self.model = None
        self.class_names = {}
        self._initialize_model()
    
    def _initialize_model(self):
        """Initialize YOLO model with error handling"""
        if YOLO is None:
            logger.warning(f"YOLO not available, detector will return empty results")
            return
        
        try:
            logger.info(f"Loading YOLO model: {self.model_name}")
            self.model = YOLO(self.model_name)
            self.class_names = self.model.names
            logger.info(f"Model loaded successfully. Classes: {len(self.class_names)}")
        except Exception as e:
            logger.error(f"Failed to load model {self.model_name}: {str(e)}")
            logger.error(traceback.format_exc())
            self.model = None
    
    def _preprocess_frame(self, frame: np.ndarray) -> Tuple[np.ndarray, float]:
        """Preprocess frame for detection"""
        original_shape = frame.shape
        scale = 1.0
        
        if LOW_END_SYSTEM and frame.shape[0] > 480:
            # Resize for performance
            new_width = int(frame.shape[1] * FRAME_RESIZE_FACTOR)
            new_height = int(frame.shape[0] * FRAME_RESIZE_FACTOR)
            frame = cv2.resize(frame, (new_width, new_height))
            scale = 1 / FRAME_RESIZE_FACTOR
        
        return frame, scale
    
    def _scale_bbox(self, bbox: np.ndarray, scale: float) -> Tuple[int, int, int, int]:
        """Scale bounding box back to original frame size"""
        x1, y1, x2, y2 = bbox
        if scale != 1.0:
            x1, y1, x2, y2 = int(x1 * scale), int(y1 * scale), int(x2 * scale), int(y2 * scale)
        return (x1, y1, x2, y2)


class VehicleDetector(BaseDetector):
    """YOLO11-based vehicle detection for Indian traffic scenarios"""
    
    # COCO class IDs for vehicle detection
    VEHICLE_CLASSES = {
        1: 'bicycle',
        2: 'car',
        3: 'motorcycle',
        4: 'airplane',
        5: 'bus',
        6: 'train',
        7: 'truck',
        8: 'boat'
    }
    
    TWO_WHEELER_CLASSES = ['bicycle', 'motorcycle']
    TWO_WHEELER_IDS = [1, 3]  # COCO IDs for bicycle and motorcycle
    
    def __init__(self, model_path: str = None, confidence: float = DETECTION_CONFIDENCE):
        model_name = model_path if model_path and os.path.exists(model_path) else 'yolo11n.pt'
        super().__init__(model_name, confidence)
        logger.info("Vehicle detector initialized")
    
    def detect(self, frame: np.ndarray, classes: List[int] = None) -> List[Detection]:
        """Detect vehicles in frame"""
        if self.model is None:
            logger.warning("Model not loaded, returning empty detections")
            return []
        
        try:
            # Preprocess frame
            processed_frame, scale = self._preprocess_frame(frame)
            
            # Run inference
            results = self.model(processed_frame, conf=self.confidence, verbose=False, device='cpu')
            
            detections = []
            for result in results:
                boxes = result.boxes
                if boxes is None:
                    continue
                    
                for box in boxes:
                    # Get class and confidence
                    class_id = int(box.cls[0].item())
                    confidence = float(box.conf[0].item())
                    
                    # Filter by classes if specified
                    if classes and class_id not in classes:
                        continue
                    
                    # Get bounding box
                    bbox = box.xyxy[0].cpu().numpy()
                    bbox = self._scale_bbox(bbox, scale)
                    
                    class_name = self.class_names.get(class_id, f'class_{class_id}')
                    
                    detection = Detection(
                        class_id=class_id,
                        class_name=class_name,
                        confidence=confidence,
                        bbox=bbox
                    )
                    detections.append(detection)
            
            return detections
            
        except Exception as e:
            logger.error(f"Vehicle detection error: {str(e)}")
            logger.error(traceback.format_exc())
            return []
    
    def detect_two_wheelers(self, frame: np.ndarray) -> List[Detection]:
        """Detect only two-wheelers (motorcycles and bicycles)"""
        return self.detect(frame, classes=self.TWO_WHEELER_IDS)
    
    def detect_all_vehicles(self, frame: np.ndarray) -> List[Detection]:
        """Detect all types of vehicles"""
        vehicle_ids = [1, 2, 3, 5, 6, 7]  # bicycle, car, motorcycle, bus, train, truck
        return self.detect(frame, classes=vehicle_ids)


class PersonDetector(BaseDetector):
    """Detects persons/riders on vehicles"""
    
    # COCO class ID for person
    PERSON_CLASS_ID = 0
    
    def __init__(self, confidence: float = DETECTION_CONFIDENCE):
        super().__init__('yolo11n.pt', confidence)
        logger.info("Person detector initialized")
    
    def detect(self, frame: np.ndarray, roi: Tuple[int, int, int, int] = None) -> List[Detection]:
        """Detect persons in frame, optionally within a region of interest"""
        if self.model is None:
            return []
        
        try:
            # Extract ROI if specified
            if roi:
                x1, y1, x2, y2 = roi
                # Ensure valid ROI
                h, w = frame.shape[:2]
                x1, y1 = max(0, x1), max(0, y1)
                x2, y2 = min(w, x2), min(h, y2)
                if x2 <= x1 or y2 <= y1:
                    roi_frame = frame
                else:
                    roi_frame = frame[y1:y2, x1:x2]
            else:
                roi_frame = frame
                x1, y1 = 0, 0
            
            # Preprocess
            processed_frame, scale = self._preprocess_frame(roi_frame)
            
            # Run inference for person class only
            results = self.model(processed_frame, conf=self.confidence, classes=[0], verbose=False, device='cpu')
            
            detections = []
            for result in results:
                boxes = result.boxes
                if boxes is None:
                    continue
                    
                for box in boxes:
                    class_id = int(box.cls[0].item())
                    confidence = float(box.conf[0].item())
                    
                    # Get bounding box
                    bbox = box.xyxy[0].cpu().numpy()
                    bbox = self._scale_bbox(bbox, scale)
                    
                    # Offset by ROI position
                    if roi:
                        bbox = (bbox[0] + x1, bbox[1] + y1, bbox[2] + x1, bbox[3] + y1)
                    
                    detection = Detection(
                        class_id=class_id,
                        class_name='person',
                        confidence=confidence,
                        bbox=tuple(int(v) for v in bbox)
                    )
                    detections.append(detection)
            
            return detections
            
        except Exception as e:
            logger.error(f"Person detection error: {str(e)}")
            return []


class HelmetDetector(BaseDetector):
    """Detects helmets using YOLO with fallback to heuristic analysis"""
    
    # COCO doesn't have helmet class, so we use person detection + head region analysis
    # For better accuracy, a custom trained helmet model would be needed
    
    def __init__(self, confidence: float = HELMET_CONFIDENCE):
        super().__init__('yolo11n.pt', confidence)
        self.face_cascade = None
        self._init_face_cascade()
        logger.info("Helmet detector initialized")
    
    def _init_face_cascade(self):
        """Initialize face cascade for head detection fallback"""
        try:
            cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
            if os.path.exists(cascade_path):
                self.face_cascade = cv2.CascadeClassifier(cascade_path)
        except Exception as e:
            logger.warning(f"Could not load face cascade: {str(e)}")
    
    def detect(self, frame: np.ndarray, rider_bboxes: List[Tuple] = None) -> List[Detection]:
        """
        Detect helmets in frame
        Since YOLO doesn't have helmet class, we analyze head regions of riders
        """
        if rider_bboxes is None or len(rider_bboxes) == 0:
            return []
        
        helmet_detections = []
        
        for rider_bbox in rider_bboxes:
            # Handle both tuple and dict formats
            if isinstance(rider_bbox, dict):
                bbox = tuple(rider_bbox.get('bbox', (0, 0, 0, 0)))
            else:
                bbox = rider_bbox
            
            x1, y1, x2, y2 = bbox
            
            # Analyze head region (upper 35% of rider)
            rider_height = y2 - y1
            rider_width = x2 - x1
            head_height = int(rider_height * 0.35)
            
            # Ensure valid region
            h, w = frame.shape[:2]
            head_y1 = max(0, y1)
            head_y2 = min(h, y1 + head_height)
            head_x1 = max(0, x1)
            head_x2 = min(w, x2)
            
            if head_y2 <= head_y1 or head_x2 <= head_x1:
                continue
            
            head_region = frame[head_y1:head_y2, head_x1:head_x2]
            
            if head_region.size == 0:
                continue
            
            # Analyze for helmet using color and edge analysis
            has_helmet, confidence = self._analyze_helmet_region(head_region)
            
            # Create detection
            helmet_bbox = (head_x1, head_y1, head_x2, head_y2)
            detection = Detection(
                class_id=1 if has_helmet else 0,
                class_name='helmet' if has_helmet else 'no_helmet',
                confidence=confidence,
                bbox=helmet_bbox
            )
            helmet_detections.append(detection)
        
        return helmet_detections
    
    def _analyze_helmet_region(self, head_region: np.ndarray) -> Tuple[bool, float]:
        """Analyze head region for helmet presence using multiple techniques"""
        if head_region.size == 0:
            return True, 0.5
        
        scores = []
        
        # Color analysis
        color_score = self._color_analysis(head_region)
        scores.append(color_score)
        
        # Edge analysis
        edge_score = self._edge_analysis(head_region)
        scores.append(edge_score)
        
        # Shape analysis
        shape_score = self._shape_analysis(head_region)
        scores.append(shape_score)
        
        # Weighted average
        weights = [0.4, 0.3, 0.3]
        final_score = sum(s * w for s, w in zip(scores, weights))
        
        has_helmet = final_score > 0.45
        
        return has_helmet, final_score
    
    def _color_analysis(self, region: np.ndarray) -> float:
        """Analyze color distribution for helmet detection"""
        try:
            hsv = cv2.cvtColor(region, cv2.COLOR_BGR2HSV)
            
            # Common helmet colors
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
        except:
            return 0.5
    
    def _edge_analysis(self, region: np.ndarray) -> float:
        """Analyze edge patterns"""
        try:
            gray = cv2.cvtColor(region, cv2.COLOR_BGR2GRAY)
            blurred = cv2.GaussianBlur(gray, (5, 5), 0)
            edges = cv2.Canny(blurred, 50, 150)
            
            edge_pixels = np.count_nonzero(edges)
            total_pixels = region.shape[0] * region.shape[1]
            edge_density = edge_pixels / total_pixels
            
            if 0.05 < edge_density < 0.25:
                return 0.7
            elif edge_density >= 0.25:
                return 0.4
            else:
                return 0.5
        except:
            return 0.5
    
    def _shape_analysis(self, region: np.ndarray) -> float:
        """Analyze shape for helmet detection"""
        try:
            gray = cv2.cvtColor(region, cv2.COLOR_BGR2GRAY)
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
            
            if circularity > 0.7:
                return 0.8
            elif circularity > 0.5:
                return 0.6
            else:
                return 0.4
        except:
            return 0.5


class NumberPlateDetector(BaseDetector):
    """Detects number plates using YOLO and OCR"""
    
    def __init__(self, confidence: float = PLATE_CONFIDENCE):
        super().__init__('yolo11n.pt', confidence)
        self.ocr_reader = None
        logger.info("Number plate detector initialized")
    
    def _init_ocr(self):
        """Initialize OCR reader lazily"""
        if self.ocr_reader is None:
            try:
                import easyocr
                self.ocr_reader = easyocr.Reader(['en'], gpu=False)
                logger.info("OCR reader initialized")
            except Exception as e:
                logger.warning(f"Could not initialize OCR: {str(e)}")
    
    def detect(self, frame: np.ndarray, vehicle_bbox: Tuple = None) -> List[Detection]:
        """
        Detect number plates in frame
        Since YOLO doesn't have plate class, we look for rectangular regions
        in the vehicle area
        """
        detections = []
        
        if vehicle_bbox:
            # Search in the lower portion of vehicle (where plates usually are)
            x1, y1, x2, y2 = vehicle_bbox
            vehicle_height = y2 - y1
            
            # Plate region: lower 40% of vehicle
            plate_y1 = y1 + int(vehicle_height * 0.6)
            plate_y2 = y2
            
            h, w = frame.shape[:2]
            plate_y1 = max(0, plate_y1)
            plate_y2 = min(h, plate_y2)
            x1, x2 = max(0, x1), min(w, x2)
            
            if plate_y2 > plate_y1 and x2 > x1:
                plate_region = frame[plate_y1:plate_y2, x1:x2]
                
                if plate_region.size > 0:
                    # Try to find rectangular contours
                    gray = cv2.cvtColor(plate_region, cv2.COLOR_BGR2GRAY)
                    
                    # Apply morphological operations
                    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
                    tophat = cv2.morphologyEx(gray, cv2.MORPH_TOPHAT, kernel)
                    blackhat = cv2.morphologyEx(gray, cv2.MORPH_BLACKHAT, kernel)
                    
                    # Combine
                    enhanced = cv2.add(gray, tophat)
                    enhanced = cv2.subtract(enhanced, blackhat)
                    
                    # Threshold
                    _, binary = cv2.threshold(enhanced, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
                    
                    # Find contours
                    contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                    
                    for contour in contours:
                        x, y, pw, ph = cv2.boundingRect(contour)
                        aspect_ratio = pw / ph if ph > 0 else 0
                        
                        # Number plates typically have aspect ratio between 2 and 6
                        if 2 < aspect_ratio < 6 and pw > 40 and ph > 10:
                            # Convert back to original frame coordinates
                            plate_bbox = (x1 + x, plate_y1 + y, x1 + x + pw, plate_y1 + y + ph)
                            
                            detection = Detection(
                                class_id=0,
                                class_name='number_plate',
                                confidence=0.7,
                                bbox=plate_bbox
                            )
                            detections.append(detection)
        
        return detections


class TrafficViolationDetector:
    """Main class for detecting traffic violations on Indian roads"""
    
    def __init__(self, device: str = 'cpu'):
        """Initialize all detectors"""
        self.device = device
        
        # Initialize individual detectors
        logger.info("Initializing Traffic Violation Detector...")
        self.vehicle_detector = VehicleDetector()
        self.person_detector = PersonDetector()
        self.helmet_detector = HelmetDetector()
        self.plate_detector = NumberPlateDetector()
        
        logger.info(f"Traffic Violation Detector initialized on {device}")
        logger.info(f"Vehicle detector ready: {self.vehicle_detector.model is not None}")
        logger.info(f"Person detector ready: {self.person_detector.model is not None}")
    
    def process_frame(self, frame: np.ndarray) -> Dict:
        """Process a single frame and detect violations"""
        start_time = time.time()
        
        result = {
            'vehicles': [],
            'violations': [],
            'detections': [],
            'processing_time': 0,
            'frame_shape': frame.shape[:2],
            'success': True
        }
        
        try:
            if frame is None or frame.size == 0:
                result['error'] = 'Empty frame'
                return result
            
            # Detect two-wheelers
            logger.debug("Detecting two-wheelers...")
            two_wheelers = self.vehicle_detector.detect_two_wheelers(frame)
            logger.debug(f"Found {len(two_wheelers)} two-wheelers")
            
            for vehicle in two_wheelers:
                # Expand vehicle box slightly for rider detection
                v_box = self._expand_box(vehicle.bbox, frame.shape, 0.15)
                
                # Detect riders on the vehicle
                riders = self.person_detector.detect(frame, v_box)
                logger.debug(f"Found {len(riders)} riders on vehicle")
                
                # Detect helmets
                rider_boxes = [r.bbox for r in riders]
                helmets = self.helmet_detector.detect(frame, rider_boxes)
                
                # Detect number plate
                plates = self.plate_detector.detect(frame, vehicle.bbox)
                
                # Create vehicle detection object
                vehicle_detection = VehicleDetection(
                    vehicle=vehicle,
                    riders=riders,
                    helmets=helmets,
                    number_plate=plates[0] if plates else None
                )
                
                # Check for violations
                violations = self._check_violations(vehicle_detection, frame)
                
                if violations:
                    vehicle_detection.violation = violations[0]['type']
                    result['violations'].extend(violations)
                
                result['vehicles'].append(vehicle_detection.to_dict())
            
            result['processing_time'] = time.time() - start_time
            
        except Exception as e:
            logger.error(f"Frame processing error: {str(e)}")
            logger.error(traceback.format_exc())
            result['error'] = str(e)
            result['success'] = False
        
        return result
    
    def _expand_box(self, bbox: Tuple, frame_shape: Tuple, factor: float = 0.1) -> Tuple:
        """Expand bounding box by a factor"""
        x1, y1, x2, y2 = bbox
        h, w = frame_shape[:2]
        
        box_w = x2 - x1
        box_h = y2 - y1
        
        new_x1 = max(0, int(x1 - box_w * factor))
        new_y1 = max(0, int(y1 - box_h * factor))
        new_x2 = min(w, int(x2 + box_w * factor))
        new_y2 = min(h, int(y2 + box_h * factor))
        
        return (new_x1, new_y1, new_x2, new_y2)
    
    def _check_violations(self, vehicle_detection: VehicleDetection, frame: np.ndarray) -> List[Dict]:
        """Check for traffic violations"""
        violations = []
        
        num_riders = len(vehicle_detection.riders)
        num_helmets = sum(1 for h in vehicle_detection.helmets if h.class_name == 'helmet')
        
        # Check for triple riding
        if num_riders > 2:
            violations.append({
                'type': 'TRIPLE_RIDING',
                'code': VIOLATION_TYPES.get('TRIPLE_RIDING', {}).get('code', 'VH002'),
                'description': f'{num_riders} persons on two-wheeler',
                'confidence': 0.9,
                'severity': 'high'
            })
        
        # Check for helmet violations
        riders_without_helmet = num_riders - num_helmets
        if riders_without_helmet > 0:
            violations.append({
                'type': 'NO_HELMET',
                'code': VIOLATION_TYPES.get('NO_HELMET', {}).get('code', 'VH001'),
                'description': f'{riders_without_helmet} rider(s) without helmet',
                'confidence': 0.8,
                'severity': 'medium',
                'riders_without_helmet': riders_without_helmet
            })
        
        return violations
    
    def draw_detections(self, frame: np.ndarray, result: Dict, 
                       draw_plates: bool = True) -> np.ndarray:
        """Draw detection boxes and labels on frame"""
        annotated_frame = frame.copy()
        
        for vehicle in result.get('vehicles', []):
            # Draw vehicle box
            bbox = vehicle['vehicle']['bbox']
            x1, y1, x2, y2 = bbox
            
            # Color based on violation
            if vehicle.get('violation'):
                color = (0, 0, 255)  # Red for violation
            else:
                color = (0, 255, 0)  # Green for compliant
            
            cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), color, 2)
            
            # Draw rider boxes
            for rider in vehicle.get('riders', []):
                rx1, ry1, rx2, ry2 = rider['bbox']
                cv2.rectangle(annotated_frame, (rx1, ry1), (rx2, ry2), (255, 165, 0), 2)
            
            # Draw helmet boxes
            for helmet in vehicle.get('helmets', []):
                hx1, hy1, hx2, hy2 = helmet['bbox']
                h_color = (0, 255, 0) if helmet['class_name'] == 'helmet' else (0, 0, 255)
                cv2.rectangle(annotated_frame, (hx1, hy1), (hx2, hy2), h_color, 2)
            
            # Draw number plate
            if draw_plates and vehicle.get('number_plate'):
                plate = vehicle['number_plate']
                px1, py1, px2, py2 = plate['bbox']
                cv2.rectangle(annotated_frame, (px1, py1), (px2, py2), (255, 0, 255), 2)
        
        return annotated_frame


def create_detector(device: str = 'cpu') -> TrafficViolationDetector:
    """Factory function to create detector instance"""
    return TrafficViolationDetector(device=device)


# For testing
if __name__ == "__main__":
    print("Testing Traffic Violation Detector...")
    detector = create_detector()
    print(f"Detector created successfully")
    print(f"Vehicle detector: {detector.vehicle_detector.model is not None}")
    print(f"Person detector: {detector.person_detector.model is not None}")