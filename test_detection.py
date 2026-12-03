"""
Test script for Traffic Violation Detection System
Run this to verify all components are working correctly
"""

import os
import sys
import cv2
import numpy as np

print("=" * 60)
print("Traffic Violation Detection System - Test Script")
print("=" * 60)

# Test 1: Check imports
print("\n[1] Testing imports...")
try:
    import numpy as np
    print("    ✓ NumPy imported successfully")
except ImportError as e:
    print(f"    ✗ NumPy import failed: {e}")
    sys.exit(1)

try:
    import cv2
    print("    ✓ OpenCV imported successfully")
except ImportError as e:
    print(f"    ✗ OpenCV import failed: {e}")
    sys.exit(1)

try:
    from ultralytics import YOLO
    print("    ✓ Ultralytics YOLO imported successfully")
except ImportError as e:
    print(f"    ✗ Ultralytics import failed: {e}")
    print("    Please install with: pip install ultralytics")
    sys.exit(1)

# Test 2: Check YOLO model
print("\n[2] Testing YOLO model loading...")
try:
    model = YOLO('yolo11n.pt')
    print("    ✓ YOLO11n model loaded successfully")
    print(f"    Model classes: {len(model.names)}")
except Exception as e:
    print(f"    ✗ Model loading failed: {e}")
    print("    Model will be downloaded on first run...")

# Test 3: Test detection on a sample image
print("\n[3] Testing detection on sample image...")
try:
    # Create a test image (black frame)
    test_frame = np.zeros((480, 640, 3), dtype=np.uint8)
    
    # Run detection
    results = model(test_frame, verbose=False)
    print("    ✓ Detection pipeline working")
except Exception as e:
    print(f"    ✗ Detection test failed: {e}")

# Test 4: Import custom modules
print("\n[4] Testing custom modules...")
try:
    from models.detector import TrafficViolationDetector, create_detector
    print("    ✓ Detector module imported")
except ImportError as e:
    print(f"    ✗ Detector import failed: {e}")
    sys.exit(1)

try:
    from models.helmet_detector import HelmetViolationDetector, LiveHelmetDetector
    print("    ✓ Helmet detector module imported")
except ImportError as e:
    print(f"    ✗ Helmet detector import failed: {e}")

try:
    from models.plate_extractor import NumberPlateExtractor
    print("    ✓ Plate extractor module imported")
except ImportError as e:
    print(f"    ✗ Plate extractor import failed: {e}")

# Test 5: Initialize main detector
print("\n[5] Testing main detector initialization...")
try:
    detector = create_detector()
    print("    ✓ TrafficViolationDetector created")
    print(f"    Vehicle detector ready: {detector.vehicle_detector.model is not None}")
    print(f"    Person detector ready: {detector.person_detector.model is not None}")
except Exception as e:
    print(f"    ✗ Detector initialization failed: {e}")

# Test 6: Run full detection on test frame
print("\n[6] Testing full detection pipeline...")
try:
    # Create a more realistic test frame
    test_frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
    
    result = detector.process_frame(test_frame)
    
    print("    ✓ Detection completed")
    print(f"    Processing time: {result.get('processing_time', 0):.3f}s")
    print(f"    Vehicles found: {len(result.get('vehicles', []))}")
    print(f"    Violations found: {len(result.get('violations', []))}")
except Exception as e:
    print(f"    ✗ Detection failed: {e}")

# Test 7: Test helmet detection
print("\n[7] Testing helmet detection...")
try:
    helmet_detector = LiveHelmetDetector()
    
    # Test with dummy rider detections
    rider_detections = [
        {'bbox': (100, 50, 200, 300), 'confidence': 0.8}
    ]
    
    helmet_result = helmet_detector.process_frame(test_frame, rider_detections)
    print("    ✓ Helmet detection working")
    print(f"    Compliant: {helmet_result.get('compliant_count', 0)}")
    print(f"    Violations: {helmet_result.get('violations_count', 0)}")
except Exception as e:
    print(f"    ✗ Helmet detection failed: {e}")

# Test 8: Check Flask app
print("\n[8] Testing Flask app import...")
try:
    from app import app, get_detector, get_live_detector
    print("    ✓ Flask app imported successfully")
except ImportError as e:
    print(f"    ✗ Flask app import failed: {e}")
except Exception as e:
    print(f"    ✗ Flask app error: {e}")

# Test 9: Check database connection (optional)
print("\n[9] Testing database connection...")
try:
    from utils.database import db_manager
    print("    ✓ Database manager imported")
    # Note: Actual connection requires MySQL running
except ImportError as e:
    print(f"    ✗ Database import failed: {e}")
except Exception as e:
    print(f"    ⚠ Database connection skipped (MySQL may not be running): {e}")

print("\n" + "=" * 60)
print("Test Complete!")
print("=" * 60)
print("\nIf all tests passed, the detection system should work.")
print("To run the Flask app: python app.py")
print("Then open: http://localhost:5000")