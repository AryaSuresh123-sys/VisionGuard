

import os
import sys
import json
import uuid
import base64
import time
from datetime import datetime
from io import BytesIO

# Flask
from flask import Flask, render_template, request, jsonify, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename

# Image processing
import cv2
import numpy as np

# YOLO
from ultralytics import YOLO

# Configuration
UPLOAD_FOLDER = 'uploads'
EVIDENCE_FOLDER = 'evidence'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'mp4', 'avi', 'mov'}
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_FILE_SIZE
CORS(app)

# Global model instance
_model = YOLO('yolo11n.pt')

def get_model():
    """Get or load YOLO model"""
    global _model
    if _model is None:
        print("Loading YOLO model...")
        # Try YOLO11 first, fallback to YOLOv8 if not available
        try:
            _model = YOLO('yolo11n.pt')
        except Exception as e:
            print(f"YOLO11 not available: {e}")
            print("Falling back to YOLOv8n...")
            _model = YOLO('yolov8n.pt')
        print("Model loaded successfully!")
    return _model

def allowed_file(filename):
    """Check if file has allowed extension"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def is_image(filename):
    """Check if file is an image"""
    ext = filename.rsplit('.', 1)[1].lower() if '.' in filename else ''
    return ext in {'png', 'jpg', 'jpeg'}

def detect_helmet_color(head_region):
    """
    Analyze head region to detect helmet using color analysis
    Returns: (has_helmet: bool, confidence: float)
    """
    if head_region is None or head_region.size == 0:
        return True, 0.5
    
    try:
        # Convert to HSV
        hsv = cv2.cvtColor(head_region, cv2.COLOR_BGR2HSV)
        
        # Helmet colors: black, white, bright colors
        # Black helmet
        lower_black = np.array([0, 0, 0])
        upper_black = np.array([180, 255, 50])
        mask_black = cv2.inRange(hsv, lower_black, upper_black)
        
        # White/bright helmet
        lower_white = np.array([0, 0, 200])
        upper_white = np.array([180, 30, 255])
        mask_white = cv2.inRange(hsv, lower_white, upper_white)
        
        # Calculate ratios
        total_pixels = head_region.shape[0] * head_region.shape[1]
        black_ratio = float(np.sum(mask_black > 0)) / total_pixels
        white_ratio = float(np.sum(mask_white > 0)) / total_pixels
        
        # Combined helmet color ratio
        helmet_ratio = float(black_ratio + white_ratio)
        
        # If more than 30% is helmet-colored, likely has helmet
        has_helmet = bool(helmet_ratio > 0.3)
        confidence = float(min(helmet_ratio * 2, 1.0))
        
        return has_helmet, confidence
        
    except Exception as e:
        print(f"Helmet detection error: {e}")
        return True, 0.5

def process_detections(frame, results):
    """Process YOLO results and extract violations"""
    detections = []
    violations = []
    
    model = get_model()
    class_names = model.names
    
    # Extract motorcycles and persons
    motorcycles = []
    persons = []
    
    for result in results:
        boxes = result.boxes
        if boxes is None:
            continue
            
        for box in boxes:
            x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
            conf = float(box.conf[0])
            cls = int(box.cls[0])
            
            class_name = class_names.get(cls, f'class_{cls}')
            
            detection = {
                'bbox': [int(x1), int(y1), int(x2), int(y2)],
                'confidence': round(conf, 2),
                'class': class_name,
                'class_id': cls
            }
            
            if cls == 3:  # Motorcycle in COCO
                motorcycles.append(detection)
            elif cls == 0:  # Person in COCO
                persons.append(detection)
    
    # For each motorcycle, find nearby persons
    for moto in motorcycles:
        mx1, my1, mx2, my2 = moto['bbox']
        moto_center_x = (mx1 + mx2) / 2
        moto_center_y = (my1 + my2) / 2
        moto_height = my2 - my1
        
        # Find riders on this motorcycle
        riders = []
        for person in persons:
            px1, py1, px2, py2 = person['bbox']
            person_center_x = (px1 + px2) / 2
            person_center_y = (py1 + py2) / 2
            
            # Check if person is near the motorcycle
            x_dist = abs(person_center_x - moto_center_x)
            y_dist = abs(person_center_y - moto_center_y)
            
            if x_dist < moto_height * 0.8 and y_dist < moto_height * 1.2:
                riders.append(person)
        
        # Analyze riders for helmets
        helmets_detected = 0
        helmet_details = []
        
        for rider in riders:
            rx1, ry1, rx2, ry2 = rider['bbox']
            rider_height = ry2 - ry1
            
            # Head region is top 30% of rider
            head_y1 = ry1
            head_y2 = ry1 + int(rider_height * 0.3)
            head_x1 = rx1
            head_x2 = rx2
            
            # Ensure valid region
            h, w = frame.shape[:2]
            head_y1 = max(0, head_y1)
            head_y2 = min(h, head_y2)
            head_x1 = max(0, head_x1)
            head_x2 = min(w, head_x2)
            
            if head_y2 > head_y1 and head_x2 > head_x1:
                head_region = frame[head_y1:head_y2, head_x1:head_x2]
                has_helmet, conf = detect_helmet_color(head_region)
                
                helmet_details.append({
                    'bbox': [head_x1, head_y1, head_x2, head_y2],
                    'has_helmet': has_helmet,
                    'confidence': round(conf, 2)
                })
                
                if has_helmet:
                    helmets_detected += 1
        
        # Determine violation status
        num_riders = len(riders)
        violation_type = None
        
        if num_riders > 2:
            violation_type = 'TRIPLE_RIDING'
        elif num_riders > 0 and helmets_detected < num_riders:
            violation_type = 'NO_HELMET'
        
        # Create vehicle detection record
        vehicle_detection = {
            'vehicle': moto,
            'riders': riders,
            'helmets': helmet_details,
            'rider_count': num_riders,
            'helmet_count': helmets_detected,
            'violation': violation_type,
            'box_color': 'red' if violation_type else 'green'
        }
        
        detections.append(vehicle_detection)
        
        if violation_type:
            violations.append({
                'type': violation_type,
                'vehicle_bbox': moto['bbox'],
                'riders': num_riders,
                'helmets': helmets_detected
            })
    
    return detections, violations

# ==================== ROUTES ====================

@app.route('/')
def index():
    """Serve the main page"""
    return render_template('index.html')

@app.route('/static/<path:path>')
def serve_static(path):
    """Serve static files"""
    return send_from_directory('static', path)

# ==================== API ROUTES ====================

@app.route('/api/detect/live', methods=['POST'])
def detect_live():
    """Process a frame from live camera"""
    try:
        # Get image data
        if 'frame' not in request.files:
            # Try base64 data
            data = request.get_json()
            if data and 'image' in data:
                # Decode base64 image
                image_data = data['image'].split(',')[-1] if ',' in data['image'] else data['image']
                img_bytes = base64.b64decode(image_data)
                nparr = np.frombuffer(img_bytes, np.uint8)
                frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            else:
                return jsonify({'success': False, 'error': 'No frame provided'})
        else:
            file = request.files['frame']
            nparr = np.frombuffer(file.read(), np.uint8)
            frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if frame is None:
            return jsonify({'success': False, 'error': 'Invalid frame'})
        
        # Resize for performance
        max_size = 640
        h, w = frame.shape[:2]
        if max(h, w) > max_size:
            scale = max_size / max(h, w)
            frame = cv2.resize(frame, None, fx=scale, fy=scale)
        
        # Run YOLO detection
        model = get_model()
        results = model(frame, conf=0.4, verbose=False)
        
        # Process results
        detections, violations = process_detections(frame, results)
        
        return jsonify({
            'success': True,
            'detections': detections,
            'violations': violations,
            'stats': {
                'vehicles': len(detections),
                'violations': len(violations),
                'processing_time': 0
            }
        })
        
    except Exception as e:
        print(f"Detection error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/detect/upload', methods=['POST'])
def detect_upload():
    """Process uploaded image or video"""
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': 'No file provided'})
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'success': False, 'error': 'No file selected'})
        
        if not allowed_file(file.filename):
            return jsonify({'success': False, 'error': 'File type not allowed'})
        
        filename = secure_filename(file.filename)
        
        if is_image(filename):
            # Process image
            nparr = np.frombuffer(file.read(), np.uint8)
            frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if frame is None:
                return jsonify({'success': False, 'error': 'Invalid image'})
            
            # Resize for performance
            max_size = 1280
            h, w = frame.shape[:2]
            if max(h, w) > max_size:
                scale = max_size / max(h, w)
                frame = cv2.resize(frame, None, fx=scale, fy=scale)
            
            # Run detection
            model = get_model()
            results = model(frame, conf=0.35, verbose=False)
            
            # Process results
            detections, violations = process_detections(frame, results)
            
            # Generate annotated image
            annotated = draw_detections(frame, detections)
            
            # Convert to base64
            _, buffer = cv2.imencode('.jpg', annotated)
            annotated_b64 = base64.b64encode(buffer).decode('utf-8')
            
            return jsonify({
                'success': True,
                'type': 'image',
                'detections': detections,
                'violations': violations,
                'annotated_image': f'data:image/jpeg;base64,{annotated_b64}',
                'stats': {
                    'vehicles': len(detections),
                    'violations': len(violations)
                }
            })
        else:
            # Process video - for simplicity, just process first frame
            # Full video processing would require more time
            return jsonify({
                'success': False, 
                'error': 'Video processing requires significant time. Please use images for best results.'
            })
            
    except Exception as e:
        print(f"Upload error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)})

def draw_detections(frame, detections):
    """Draw detection boxes on frame"""
    annotated = frame.copy()
    
    for det in detections:
        # Vehicle box
        vx1, vy1, vx2, vy2 = det['vehicle']['bbox']
        color = (0, 0, 255) if det['violation'] else (0, 255, 0)  # Red if violation, green if OK
        cv2.rectangle(annotated, (vx1, vy1), (vx2, vy2), color, 3)
        
        # Label
        label = f"Motorcycle"
        if det['violation']:
            label += f" - {det['violation']}"
        cv2.putText(annotated, label, (vx1, vy1 - 10), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
        
        # Rider boxes
        for rider in det['riders']:
            rx1, ry1, rx2, ry2 = rider['bbox']
            cv2.rectangle(annotated, (rx1, ry1), (rx2, ry2), (255, 165, 0), 2)
        
        # Helmet indicators
        for helmet in det.get('helmets', []):
            hx1, hy1, hx2, hy2 = helmet['bbox']
            h_color = (0, 255, 0) if helmet['has_helmet'] else (0, 0, 255)
            cv2.rectangle(annotated, (hx1, hy1), (hx2, hy2), h_color, 2)
            h_label = "Helmet" if helmet['has_helmet'] else "No Helmet"
            cv2.putText(annotated, h_label, (hx1, hy1 - 5),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.4, h_color, 1)
    
    return annotated

# ==================== MAIN ====================

if __name__ == '__main__':
    print("=" * 50)
    print("Traffic Violation Detection System")
    print("=" * 50)
    
    # Create folders
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    os.makedirs(EVIDENCE_FOLDER, exist_ok=True)
    
    # Preload model
    print("Preloading YOLO model...")
    get_model()
    
    # Run app
    print("\nStarting server on http://localhost:5000")
    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)