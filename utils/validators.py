"""
Validators Module for Traffic Violation Detection System
Contains validation functions for inputs, files, and data
Author: AI Traffic System
Version: 1.0.0
"""

import re
import os
from typing import Tuple, Optional, List, Dict
from datetime import datetime
import json

# Import configuration
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import (
    ALLOWED_IMAGE_EXTENSIONS, ALLOWED_VIDEO_EXTENSIONS,
    INDIAN_STATE_CODES, VIOLATION_TYPES, MAX_CONTENT_LENGTH
)


class InputValidator:
    """Validates user inputs and form data"""
    
    @staticmethod
    def validate_string(value: str, min_length: int = 1, max_length: int = 255,
                       pattern: str = None, field_name: str = 'Field') -> Tuple[bool, str]:
        """Validate a string input"""
        if value is None:
            return False, f"{field_name} is required"
        
        if not isinstance(value, str):
            return False, f"{field_name} must be a string"
        
        if len(value) < min_length:
            return False, f"{field_name} must be at least {min_length} characters"
        
        if len(value) > max_length:
            return False, f"{field_name} must be at most {max_length} characters"
        
        if pattern and not re.match(pattern, value):
            return False, f"{field_name} format is invalid"
        
        return True, "Valid"
    
    @staticmethod
    def validate_integer(value, min_val: int = None, max_val: int = None,
                        field_name: str = 'Field') -> Tuple[bool, str]:
        """Validate an integer input"""
        try:
            int_value = int(value)
            
            if min_val is not None and int_value < min_val:
                return False, f"{field_name} must be at least {min_val}"
            
            if max_val is not None and int_value > max_val:
                return False, f"{field_name} must be at most {max_val}"
            
            return True, "Valid"
        except (ValueError, TypeError):
            return False, f"{field_name} must be a valid integer"
    
    @staticmethod
    def validate_float(value, min_val: float = None, max_val: float = None,
                      field_name: str = 'Field') -> Tuple[bool, str]:
        """Validate a float input"""
        try:
            float_value = float(value)
            
            if min_val is not None and float_value < min_val:
                return False, f"{field_name} must be at least {min_val}"
            
            if max_val is not None and float_value > max_val:
                return False, f"{field_name} must be at most {max_val}"
            
            return True, "Valid"
        except (ValueError, TypeError):
            return False, f"{field_name} must be a valid number"
    
    @staticmethod
    def validate_date(value: str, format: str = '%Y-%m-%d',
                     field_name: str = 'Date') -> Tuple[bool, str]:
        """Validate a date string"""
        try:
            datetime.strptime(value, format)
            return True, "Valid"
        except ValueError:
            return False, f"{field_name} must be in format {format}"
    
    @staticmethod
    def validate_enum(value: str, allowed_values: List[str],
                     field_name: str = 'Field') -> Tuple[bool, str]:
        """Validate that value is in allowed list"""
        if value not in allowed_values:
            return False, f"{field_name} must be one of: {', '.join(allowed_values)}"
        return True, "Valid"


class FileValidator:
    """Validates files and file uploads"""
    
    @staticmethod
    def validate_extension(filename: str, allowed_extensions: set) -> Tuple[bool, str]:
        """Validate file extension"""
        if '.' not in filename:
            return False, "File must have an extension"
        
        extension = filename.rsplit('.', 1)[1].lower()
        
        if extension not in allowed_extensions:
            return False, f"File extension '{extension}' is not allowed. Allowed: {', '.join(allowed_extensions)}"
        
        return True, "Valid"
    
    @staticmethod
    def validate_file_size(file_size: int, max_size: int = MAX_CONTENT_LENGTH) -> Tuple[bool, str]:
        """Validate file size"""
        if file_size > max_size:
            max_mb = max_size / (1024 * 1024)
            return False, f"File size exceeds maximum allowed ({max_mb}MB)"
        
        if file_size == 0:
            return False, "File is empty"
        
        return True, "Valid"
    
    @staticmethod
    def validate_image_file(filename: str) -> Tuple[bool, str]:
        """Validate image file"""
        return FileValidator.validate_extension(filename, ALLOWED_IMAGE_EXTENSIONS)
    
    @staticmethod
    def validate_video_file(filename: str) -> Tuple[bool, str]:
        """Validate video file"""
        return FileValidator.validate_extension(filename, ALLOWED_VIDEO_EXTENSIONS)
    
    @staticmethod
    def validate_upload_file(filename: str, file_size: int) -> Tuple[bool, str]:
        """Validate uploaded file"""
        # Check extension
        ext_valid, ext_msg = FileValidator.validate_extension(
            filename, 
            ALLOWED_IMAGE_EXTENSIONS | ALLOWED_VIDEO_EXTENSIONS
        )
        if not ext_valid:
            return False, ext_msg
        
        # Check size
        size_valid, size_msg = FileValidator.validate_file_size(file_size)
        if not size_valid:
            return False, size_msg
        
        return True, "Valid"


class NumberPlateValidator:
    """Validates Indian number plates"""
    
    # Indian number plate patterns
    OLD_FORMAT_PATTERN = r'^[A-Z]{2}[0-9]{2}[A-Z]{1,2}[0-9]{4}$'
    NEW_FORMAT_PATTERN = r'^[A-Z]{2}[0-9]{2}[A-Z]{2}[0-9]{4}$'
    BH_SERIES_PATTERN = r'^[0-9]{2}BH[0-9]{4}[A-Z]{2}$'
    SPECIAL_PATTERN = r'^[A-Z]{2,3}[0-9]{1,4}$'
    
    @staticmethod
    def clean_number_plate(plate_text: str) -> str:
        """Clean and normalize number plate text"""
        if not plate_text:
            return ""
        
        # Remove spaces and special characters
        cleaned = re.sub(r'[^A-Z0-9]', '', plate_text.upper())
        return cleaned
    
    @staticmethod
    def validate_format(plate_text: str) -> Tuple[bool, str, str]:
        """Validate number plate format and return format type"""
        if not plate_text:
            return False, "Empty plate number", None
        
        cleaned = NumberPlateValidator.clean_number_plate(plate_text)
        
        if len(cleaned) < 6:
            return False, "Number plate too short", None
        
        if len(cleaned) > 12:
            return False, "Number plate too long", None
        
        # Check BH series
        if re.match(NumberPlateValidator.BH_SERIES_PATTERN, cleaned):
            return True, "Valid BH Series format", "BH_SERIES"
        
        # Check new format (AA00AA0000)
        if re.match(NumberPlateValidator.NEW_FORMAT_PATTERN, cleaned):
            # Validate state code
            state_code = cleaned[:2]
            if state_code in INDIAN_STATE_CODES:
                return True, "Valid new format", "NEW_FORMAT"
            return False, f"Invalid state code: {state_code}", "NEW_FORMAT"
        
        # Check old format (AA00A0000 or AA00AA0000)
        if re.match(NumberPlateValidator.OLD_FORMAT_PATTERN, cleaned):
            state_code = cleaned[:2]
            if state_code in INDIAN_STATE_CODES:
                return True, "Valid old format", "OLD_FORMAT"
            return False, f"Invalid state code: {state_code}", "OLD_FORMAT"
        
        # Check special vehicle format
        if re.match(NumberPlateValidator.SPECIAL_PATTERN, cleaned):
            return True, "Special vehicle format", "SPECIAL"
        
        return False, "Unknown number plate format", None
    
    @staticmethod
    def extract_state(plate_text: str) -> Optional[str]:
        """Extract state code from number plate"""
        cleaned = NumberPlateValidator.clean_number_plate(plate_text)
        
        if len(cleaned) >= 2:
            state_code = cleaned[:2]
            if state_code in INDIAN_STATE_CODES:
                return state_code
        
        return None
    
    @staticmethod
    def format_number_plate(plate_text: str) -> str:
        """Format number plate with proper spacing"""
        cleaned = NumberPlateValidator.clean_number_plate(plate_text)
        
        if len(cleaned) >= 10:
            # Format: AA 00 AA 0000
            return f"{cleaned[:2]} {cleaned[2:4]} {cleaned[4:6]} {cleaned[6:]}"
        elif len(cleaned) >= 8:
            # Format: AA 00 A 0000 or AA 00 AA 00
            return f"{cleaned[:2]} {cleaned[2:4]} {cleaned[4:]}"
        else:
            return cleaned
    
    @staticmethod
    def validate_indian_plate(plate_text: str) -> Tuple[bool, Dict]:
        """Comprehensive validation of Indian number plate"""
        cleaned = NumberPlateValidator.clean_number_plate(plate_text)
        valid, message, format_type = NumberPlateValidator.validate_format(cleaned)
        state = NumberPlateValidator.extract_state(cleaned) if valid else None
        formatted = NumberPlateValidator.format_number_plate(cleaned) if valid else cleaned
        
        return valid, {
            'original': plate_text,
            'cleaned': cleaned,
            'formatted': formatted,
            'format_type': format_type,
            'state_code': state,
            'message': message
        }


class ViolationValidator:
    """Validates violation types and data"""
    
    @staticmethod
    def validate_violation_type(violation_type: str) -> Tuple[bool, str]:
        """Validate violation type"""
        violation_keys = list(VIOLATION_TYPES.keys())
        violation_names = [v['name'] for v in VIOLATION_TYPES.values()]
        
        if violation_type in violation_keys:
            return True, "Valid"
        
        if violation_type in violation_names:
            return True, "Valid"
        
        return False, f"Invalid violation type. Allowed: {', '.join(violation_keys)}"
    
    @staticmethod
    def validate_confidence(confidence: float) -> Tuple[bool, str]:
        """Validate detection confidence score"""
        if not isinstance(confidence, (int, float)):
            return False, "Confidence must be a number"
        
        if confidence < 0 or confidence > 1:
            return False, "Confidence must be between 0 and 1"
        
        return True, "Valid"
    
    @staticmethod
    def validate_violation_data(data: Dict) -> Tuple[bool, List[str]]:
        """Validate complete violation data"""
        errors = []
        
        # Required fields
        required_fields = ['violation_type', 'confidence', 'source_file']
        
        for field in required_fields:
            if field not in data:
                errors.append(f"Missing required field: {field}")
        
        # Validate violation type
        if 'violation_type' in data:
            valid, msg = ViolationValidator.validate_violation_type(data['violation_type'])
            if not valid:
                errors.append(msg)
        
        # Validate confidence
        if 'confidence' in data:
            valid, msg = ViolationValidator.validate_confidence(data['confidence'])
            if not valid:
                errors.append(msg)
        
        # Validate number plate if provided
        if 'number_plate' in data and data['number_plate']:
            valid, plate_info = NumberPlateValidator.validate_indian_plate(data['number_plate'])
            if not valid:
                errors.append(f"Invalid number plate: {plate_info['message']}")
        
        return len(errors) == 0, errors


class APIValidator:
    """Validates API requests and responses"""
    
    @staticmethod
    def validate_pagination(page: int, per_page: int, max_per_page: int = 100) -> Tuple[bool, Dict]:
        """Validate pagination parameters"""
        errors = []
        
        if page < 1:
            errors.append("Page must be at least 1")
        
        if per_page < 1:
            errors.append("Per page must be at least 1")
        
        if per_page > max_per_page:
            errors.append(f"Per page cannot exceed {max_per_page}")
        
        return len(errors) == 0, {'errors': errors, 'page': max(1, page), 'per_page': min(per_page, max_per_page)}
    
    @staticmethod
    def validate_filter_params(params: Dict, allowed_filters: List[str]) -> Tuple[bool, Dict]:
        """Validate filter parameters"""
        invalid_params = []
        valid_params = {}
        
        for key, value in params.items():
            if key in allowed_filters:
                valid_params[key] = value
            else:
                invalid_params.append(key)
        
        return len(invalid_params) == 0, {'valid': valid_params, 'invalid': invalid_params}
    
    @staticmethod
    def validate_json_request(request_data: Dict, required_fields: List[str]) -> Tuple[bool, List[str]]:
        """Validate JSON request body"""
        errors = []
        
        for field in required_fields:
            if field not in request_data:
                errors.append(f"Missing required field: {field}")
        
        return len(errors) == 0, errors


class DetectionValidator:
    """Validates detection results"""
    
    @staticmethod
    def validate_bbox(bbox: List, image_width: int = None, image_height: int = None) -> Tuple[bool, str]:
        """Validate bounding box coordinates"""
        if not isinstance(bbox, (list, tuple)):
            return False, "Bounding box must be a list or tuple"
        
        if len(bbox) != 4:
            return False, "Bounding box must have exactly 4 values [x1, y1, x2, y2]"
        
        try:
            x1, y1, x2, y2 = [float(v) for v in bbox]
        except (ValueError, TypeError):
            return False, "Bounding box values must be numeric"
        
        if x1 >= x2 or y1 >= y2:
            return False, "Invalid bounding box coordinates (x1,y1 must be less than x2,y2)"
        
        if x1 < 0 or y1 < 0:
            return False, "Bounding box coordinates cannot be negative"
        
        if image_width and x2 > image_width:
            return False, "Bounding box exceeds image width"
        
        if image_height and y2 > image_height:
            return False, "Bounding box exceeds image height"
        
        return True, "Valid"
    
    @staticmethod
    def validate_detection_result(result: Dict) -> Tuple[bool, List[str]]:
        """Validate a detection result"""
        errors = []
        
        required_fields = ['class_name', 'confidence', 'bbox']
        
        for field in required_fields:
            if field not in result:
                errors.append(f"Missing detection field: {field}")
        
        if 'confidence' in result:
            valid, msg = ViolationValidator.validate_confidence(result['confidence'])
            if not valid:
                errors.append(msg)
        
        if 'bbox' in result:
            valid, msg = DetectionValidator.validate_bbox(result['bbox'])
            if not valid:
                errors.append(msg)
        
        return len(errors) == 0, errors


# Utility functions
def sanitize_filename(filename: str) -> str:
    """Sanitize filename for safe file system use"""
    import re
    from werkzeug.utils import secure_filename
    
    # Remove potentially dangerous characters
    sanitized = secure_filename(filename)
    
    # Replace spaces with underscores
    sanitized = sanitized.replace(' ', '_')
    
    # Remove multiple consecutive underscores
    sanitized = re.sub(r'_+', '_', sanitized)
    
    return sanitized


def validate_request_headers(headers: Dict, required_headers: List[str]) -> Tuple[bool, List[str]]:
    """Validate request headers"""
    missing = []
    
    for header in required_headers:
        if header.lower() not in [h.lower() for h in headers.keys()]:
            missing.append(header)
    
    return len(missing) == 0, missing


if __name__ == "__main__":
    # Test validators
    print("Testing Number Plate Validator...")
    
    test_plates = [
        "MH 12 AB 1234",
        "KA 01 CD 5678",
        "DL 4C AF 9999",
        "UP 32 DE 4567",
        "12BH2345AB",
        "INVALID"
    ]
    
    for plate in test_plates:
        valid, info = NumberPlateValidator.validate_indian_plate(plate)
        print(f"{plate}: {'Valid' if valid else 'Invalid'} - {info}")
    
    print("\nAll validators loaded successfully!")