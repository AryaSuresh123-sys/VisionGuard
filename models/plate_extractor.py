"""
Number Plate Extraction Module for Traffic Violation Detection System
Handles detection, extraction, and OCR of Indian number plates
Author: AI Traffic System
Version: 1.0.0
"""

import os
import sys
import cv2
import numpy as np
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
import re
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import PLATE_CONFIDENCE, INDIAN_STATE_CODES, LOW_END_SYSTEM


@dataclass
class PlateDetection:
    """Data class for number plate detection result"""
    bbox: Tuple[int, int, int, int]
    plate_text: str
    confidence: float
    state_code: Optional[str]
    is_valid: bool
    plate_image: Optional[np.ndarray] = None
    
    def to_dict(self) -> Dict:
        return {'bbox': list(self.bbox), 'plate_text': self.plate_text,
            'confidence': round(self.confidence, 4), 'state_code': self.state_code,
            'is_valid': self.is_valid}


class IndianPlateValidator:
    """Validates Indian number plate formats"""
    
    # Indian number plate patterns
    PATTERNS = {
        'new_format': re.compile(r'^[A-Z]{2}[0-9]{2}[A-Z]{2}[0-9]{4}$'),
        'old_format': re.compile(r'^[A-Z]{2}[0-9]{2}[A-Z]{1,2}[0-9]{4}$'),
        'bh_series': re.compile(r'^[0-9]{2}BH[0-9]{4}[A-Z]{2}$'),
        'special': re.compile(r'^[A-Z]{2,3}[0-9]{1,4}$'),
        'defence': re.compile(r'^[0-9]{1,2}[A-Z]{1,2}[0-9]{4,6}$'),
        'diplomatic': re.compile(r'^[0-9]{2}CD[0-9]{4}$')
    }
    
    @staticmethod
    def clean_text(text: str) -> str:
        """Clean and normalize plate text"""
        return re.sub(r'[^A-Z0-9]', '', text.upper()) if text else ""
    
    @staticmethod
    def validate_format(text: str) -> Tuple[bool, str, Optional[str]]:
        """Validate number plate format"""
        cleaned = IndianPlateValidator.clean_text(text)
        
        if len(cleaned) < 6:
            return False, "Plate number too short", None
        
        # Check each pattern
        for format_name, pattern in IndianPlateValidator.PATTERNS.items():
            if pattern.match(cleaned):
                # Validate state code for standard formats
                if format_name in ['new_format', 'old_format']:
                    state_code = cleaned[:2]
                    if state_code not in INDIAN_STATE_CODES:
                        return False, f"Invalid state code: {state_code}", format_name
                    return True, "Valid plate", format_name
                return True, "Valid plate", format_name
        
        return False, "Unknown plate format", None
    
    @staticmethod
    def extract_state(text: str) -> Optional[str]:
        """Extract state code from plate"""
        code = IndianPlateValidator.clean_text(text)[:2]
        return code if code in INDIAN_STATE_CODES else None
    
    @staticmethod
    def format_plate(text: str) -> str:
        """Format plate text with proper spacing"""
        cleaned = IndianPlateValidator.clean_text(text)
        
        if len(cleaned) >= 10:
            return f"{cleaned[:2]} {cleaned[2:4]} {cleaned[4:6]} {cleaned[6:]}"
        return f"{cleaned[:2]} {cleaned[2:4]} {cleaned[4:]}" if len(cleaned) >= 8 else cleaned


class PlateImageProcessor:
    """Processes plate images for OCR"""
    
    def __init__(self):
    def preprocess_for_ocr(self, plate_image: np.ndarray) -> np.ndarray:
        """Preprocess plate image for better OCR accuracy"""
        if plate_image is None or plate_image.size == 0:
            return None
        
        try:
            # Convert to grayscale
            if len(plate_image.shape) == 3:
                gray = cv2.cvtColor(plate_image, cv2.COLOR_BGR2GRAY)
            else:
                gray = plate_image.copy()
            
            # Resize if too small
            h, w = gray.shape
            if h < 30 or w < 100:
                scale = max(30/h, 100/w)
                gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
            
            # Apply bilateral filter to remove noise while keeping edges
            filtered = cv2.bilateralFilter(gray, 11, 17, 17)
            
            # Apply adaptive thresholding
            binary = cv2.adaptiveThreshold(
                filtered, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                cv2.THRESH_BINARY, 11, 2
            )
            
            # Morphological operations to clean up
            kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
            binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)
            binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel)
            
            return binary
            
        except Exception as e:
            logger.error(f"Preprocessing error: {str(e)}")
            return None
    
    def enhance_plate(self, plate_image: np.ndarray) -> np.ndarray:
        """Enhance plate image quality"""
        if plate_image is None or plate_image.size == 0:
            return None
        
        try:
            # Convert to grayscale
            if len(plate_image.shape) == 3:
                gray = cv2.cvtColor(plate_image, cv2.COLOR_BGR2GRAY)
            else:
                gray = plate_image.copy()
            
            # Increase contrast
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            enhanced = clahe.apply(gray)
            
            # Sharpen
            kernel = np.array([[-1, -1, -1],
                             [-1,  9, -1],
                             [-1, -1, -1]])
            sharpened = cv2.filter2D(enhanced, -1, kernel)
            
            return sharpened
            
        except Exception as e:
            logger.error(f"Enhancement error: {str(e)}")
            return plate_image
    
    def extract_characters(self, plate_image: np.ndarray) -> List[np.ndarray]:
        """Extract individual characters from plate"""
        if plate_image is None or plate_image.size == 0:
            return []
        
        try:
            # Preprocess
            processed = self.preprocess_for_ocr(plate_image)
            if processed is None:
                return []
            
            # Find contours
            contours, _ = cv2.findContours(
                processed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
            )
            
            characters = []
            plate_h, plate_w = processed.shape
            
            for contour in contours:
                x, y, w, h = cv2.boundingRect(contour)
                
                # Filter by aspect ratio and size
                aspect_ratio = w / h if h > 0 else 0
                
                if (0.1 < aspect_ratio < 1.0 and 
                    w > plate_w * 0.03 and h > plate_h * 0.3 and
                    w < plate_w * 0.4 and h < plate_h * 0.95):
                    
                    # Extract character
                    char_img = processed[y:y+h, x:x+w]
                    
                    # Pad to square
                    char_img = self._pad_to_square(char_img)
                    characters.append((x, char_img))
            
            # Sort by x position
            characters.sort(key=lambda x: x[0])
            
            return [char for _, char in characters]
            
        except Exception as e:
            logger.error(f"Character extraction error: {str(e)}")
            return []
    
    def _pad_to_square(self, image: np.ndarray, size: int = 32) -> np.ndarray:
        """Pad image to square"""
        h, w = image.shape[:2]
        max_dim = max(h, w, size)
        
        if len(image.shape) == 3:
            padded = np.zeros((max_dim, max_dim, 3), dtype=np.uint8)
        else:
            padded = np.zeros((max_dim, max_dim), dtype=np.uint8)
        
        # Center the image
        y_offset = (max_dim - h) // 2
        x_offset = (max_dim - w) // 2
        padded[y_offset:y_offset+h, x_offset:x_offset+w] = image
        
        return cv2.resize(padded, (size, size))


class PlateOCR:
    """OCR engine for number plate recognition"""
    
    def __init__(self, use_easyocr: bool = True):
        """Initialize OCR engine"""
        self.easyocr_reader = None
        self.use_easyocr = use_easyocr
        self._initialize_ocr()
    
    def _initialize_ocr(self):
        """Initialize OCR reader"""
        if self.use_easyocr:
            try:
                import easyocr
                self.easyocr_reader = easyocr.Reader(['en'], gpu=False)
                logger.info("EasyOCR initialized for plate recognition")
            except ImportError:
                logger.warning("EasyOCR not available, using fallback OCR")
                self.use_easyocr = False
            except Exception as e:
                logger.warning(f"EasyOCR initialization failed: {str(e)}")
                self.use_easyocr = False
    
    def read_plate(self, plate_image: np.ndarray) -> Tuple[str, float]:
        """Read text from plate image"""
        if plate_image is None or plate_image.size == 0:
            return None, 0.0
        
        if self.use_easyocr and self.easyocr_reader:
            return self._read_with_easyocr(plate_image)
        else:
            return self._read_with_tesseract(plate_image)
    
    def _read_with_easyocr(self, plate_image: np.ndarray) -> Tuple[str, float]:
        """Read plate using EasyOCR"""
        try:
            results = self.easyocr_reader.readtext(
                plate_image,
                allowlist='ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789',
                width_ths=1.0,
                height_ths=1.0
            )
            
            if results:
                # Combine all detected texts
                texts = []
                total_conf = 0
                for detection in results:
                    bbox, text, conf = detection
                    texts.append(text.upper())
                    total_conf += conf
                
                combined_text = ''.join(texts)
                avg_conf = total_conf / len(results)
                
                # Clean the text
                cleaned = IndianPlateValidator.clean_text(combined_text)
                
                return cleaned, avg_conf
            
            return None, 0.0
            
        except Exception as e:
            logger.error(f"EasyOCR error: {str(e)}")
            return None, 0.0
    
    def _read_with_tesseract(self, plate_image: np.ndarray) -> Tuple[str, float]:
        """Read plate using Tesseract OCR (fallback)"""
        try:
            import pytesseract
            
            # Configure for plate recognition
            config = '--psm 7 --oem 3 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'
            
            text = pytesseract.image_to_string(plate_image, config=config)
            text = IndianPlateValidator.clean_text(text)
            
            # Get confidence
            data = pytesseract.image_to_data(plate_image, config=config, output_type=pytesseract.Output.DICT)
            confidences = [int(c) for c in data['conf'] if c != '-1']
            avg_conf = sum(confidences) / len(confidences) / 100 if confidences else 0.5
            
            return text, avg_conf
            
        except ImportError:
            logger.warning("Tesseract not available")
            return None, 0.0
        except Exception as e:
            logger.error(f"Tesseract OCR error: {str(e)}")
            return None, 0.0


class NumberPlateExtractor:
    """Main class for number plate extraction"""
    
    def __init__(self, confidence_threshold: float = PLATE_CONFIDENCE):
        """Initialize plate extractor"""
        self.confidence_threshold = confidence_threshold
        self.image_processor = PlateImageProcessor()
        self.ocr = PlateOCR()
        self.validator = IndianPlateValidator()
    
    def extract_plate(self, frame: np.ndarray, plate_bbox: Tuple[int, int, int, int] = None,
                     vehicle_bbox: Tuple[int, int, int, int] = None) -> PlateDetection:
        """Extract and read number plate from frame"""
        try:
            # Detect plate region if not provided
            if plate_bbox is None and vehicle_bbox is not None:
                plate_bbox = self._detect_plate_region(frame, vehicle_bbox)
            
            if plate_bbox is None:
                return self._empty_detection()
            
            # Extract plate image
            x1, y1, x2, y2 = plate_bbox
            plate_image = frame[y1:y2, x1:x2]
            
            if plate_image.size == 0:
                return self._empty_detection()
            
            # Enhance plate image
            enhanced = self.image_processor.enhance_plate(plate_image)
            
            # Read plate text
            plate_text, confidence = self.ocr.read_plate(enhanced or plate_image)
            plate_text, confidence = self.ocr.read_plate(
                            enhanced if enhanced is not None else plate_image)
            
            if plate_text:
                # Validate plate
                is_valid, message, format_type = self.validator.validate_format(plate_text)
                state_code = self.validator.extract_state(plate_text)
                formatted_text = self.validator.format_plate(plate_text)
                
                return PlateDetection(
                    bbox=plate_bbox,
                    plate_text=formatted_text,
                    confidence=confidence,
                    state_code=state_code,
                    is_valid=is_valid,
                    plate_image=plate_image
                )
            
            return self._empty_detection()
            
        except Exception as e:
            logger.error(f"Plate extraction error: {str(e)}")
            return self._empty_detection()
    
    def _detect_plate_region(self, frame: np.ndarray, 
                            vehicle_bbox: Tuple[int, int, int, int]) -> Optional[Tuple[int, int, int, int]]:
        """Estimate the plate with a simple centered crop near the vehicle bottom."""
        try:
            vx1, vy1, vx2, vy2 = vehicle_bbox
            frame_height, frame_width = frame.shape[:2]
            vx1 = max(0, min(vx1, frame_width))
            vx2 = max(0, min(vx2, frame_width))
            vy1 = max(0, min(vy1, frame_height))
            vy2 = max(0, min(vy2, frame_height))

            vehicle_width = vx2 - vx1
            vehicle_height = vy2 - vy1
            if vehicle_width <= 0 or vehicle_height <= 0:
                return None

            plate_height = max(1, int(vehicle_height * 0.15))
            plate_width = max(1, int(vehicle_width * 0.6))
            plate_x = vx1 + (vehicle_width - plate_width) // 2
            plate_y = vy2 - plate_height - int(vehicle_height * 0.1)
            plate_x = max(vx1, min(plate_x, vx2 - plate_width))
            plate_y = max(vy1, min(plate_y, vy2 - plate_height))

            return (plate_x, plate_y, plate_x + plate_width, plate_y + plate_height)
            
        except Exception as e:
            logger.error(f"Plate region detection error: {str(e)}")
            return None
    
    def _empty_detection(self) -> PlateDetection:
        """Return empty detection result"""
        return PlateDetection(
            bbox=(0, 0, 0, 0),
            plate_text='',
            confidence=0.0,
            state_code=None,
            is_valid=False
        )
    
    def extract_from_image(self, image_path: str) -> PlateDetection:
        """Extract plate from image file"""
        try:
            image = cv2.imread(image_path)
            if image is None:
                return self._empty_detection()
            
            return self.extract_plate(image)
            
        except Exception as e:
            logger.error(f"Image extraction error: {str(e)}")
            return self._empty_detection()
    
    def batch_extract(self, frame: np.ndarray, 
                     bboxes: List[Tuple[int, int, int, int]]) -> List[PlateDetection]:
        """Extract plates from multiple regions"""
        results = []
        for bbox in bboxes:
            detection = self.extract_plate(frame, plate_bbox=bbox)
            results.append(detection)
        return results


if __name__ == "__main__":
    print("Number Plate Extraction Module")
    print("Use NumberPlateExtractor for plate detection and OCR")
    print("Use IndianPlateValidator for plate validation")