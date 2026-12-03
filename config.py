"""
Configuration settings for Traffic Violation Detection System
Author: AI Traffic System
Version: 1.0.0
"""

import os
from pathlib import Path

# Base Directory
BASE_DIR = Path(__file__).resolve().parent

# Upload Configuration
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
IMAGE_FOLDER = os.path.join(UPLOAD_FOLDER, 'images')
VIDEO_FOLDER = os.path.join(UPLOAD_FOLDER, 'videos')
EVIDENCE_FOLDER = os.path.join(UPLOAD_FOLDER, 'evidence')

# Allowed Extensions
ALLOWED_IMAGE_EXTENSIONS = {'png', 'jpg', 'jpeg', 'bmp', 'webp'}
ALLOWED_VIDEO_EXTENSIONS = {'mp4', 'avi', 'mov', 'mkv', 'wmv', 'flv'}
MAX_CONTENT_LENGTH = 100 * 1024 * 1024  # 100MB max file size

# Database Configuration (XAMPP MySQL)
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '',
    'database': 'traffic_violation_db',
    'port': 3306,
    'charset': 'utf8mb4',
    'collation': 'utf8mb4_unicode_ci'
}

# Database Connection String
SQLALCHEMY_DATABASE_URI = f"mysql+pymysql://{DB_CONFIG['user']}:{DB_CONFIG['password']}@{DB_CONFIG['host']}:{DB_CONFIG['port']}/{DB_CONFIG['database']}"
SQLALCHEMY_TRACK_MODIFICATIONS = False

# YOLO Model Configuration
YOLO_MODEL_PATH = os.path.join(BASE_DIR, 'models', 'yolo_weights')
HELMET_MODEL_PATH = os.path.join(YOLO_MODEL_PATH, 'helmet_detection.pt')
VEHICLE_MODEL_PATH = os.path.join(YOLO_MODEL_PATH, 'yolo11n.pt')
PLATE_MODEL_PATH = os.path.join(YOLO_MODEL_PATH, 'number_plate.pt')

# Detection Parameters
DETECTION_CONFIDENCE = 0.45
NMS_THRESHOLD = 0.50
HELMET_CONFIDENCE = 0.50
PLATE_CONFIDENCE = 0.60

# Video Processing Configuration
VIDEO_FRAME_SKIP = 5  # Process every 5th frame for performance
VIDEO_FPS_OUTPUT = 20
EVIDENCE_IMAGE_QUALITY = 95

# Violation Types for Indian Roads
VIOLATION_TYPES = {
    'NO_HELMET': {
        'name': 'Not Wearing Helmet',
        'code': 'VH001',
        'description': 'Rider/Passenger not wearing helmet',
        'penalty_amount': 1000
    },
    'TRIPLE_RIDING': {
        'name': 'Triple Riding',
        'code': 'VH002',
        'description': 'More than two persons on two-wheeler',
        'penalty_amount': 1000
    },
    'RED_LIGHT_JUMP': {
        'name': 'Jumping Red Light',
        'code': 'VH003',
        'description': 'Violating traffic signal',
        'penalty_amount': 5000
    },
    'FOOTPATH_DRIVING': {
        'name': 'Driving on Footpath',
        'code': 'VH004',
        'description': 'Two-wheeler on footpath/cycle track',
        'penalty_amount': 500
    },
    'NO_NUMBER_PLATE': {
        'name': 'No Number Plate',
        'code': 'VH005',
        'description': 'Vehicle without valid number plate',
        'penalty_amount': 1000
    },
    'WRONG_SIDE': {
        'name': 'Wrong Side Driving',
        'code': 'VH006',
        'description': 'Driving in wrong direction',
        'penalty_amount': 500
    }
}

# Indian State Codes for Number Plates
INDIAN_STATE_CODES = [
    'AP', 'AR', 'AS', 'BR', 'CG', 'CH', 'DD', 'DL', 'DN', 'GA',
    'GJ', 'HP', 'HR', 'JH', 'JK', 'KA', 'KL', 'LD', 'MH', 'ML',
    'MN', 'MP', 'MZ', 'NL', 'OD', 'PB', 'PY', 'RJ', 'SK', 'TN',
    'TR', 'TS', 'UK', 'UP', 'WB', 'AN', 'DNH', 'LA', 'LD'
]

# Flask Secret Key
SECRET_KEY = os.environ.get('SECRET_KEY', 'traffic_violation_secret_key_2024')

# Logging Configuration
LOG_FOLDER = os.path.join(BASE_DIR, 'logs')
LOG_LEVEL = 'INFO'
LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'

# API Configuration
API_PREFIX = '/api/v1'
CORS_ORIGINS = '*'

# Performance Settings for Low-End Systems
LOW_END_SYSTEM = True  # Set True for 8GB RAM systems
MAX_CONCURRENT_DETECTIONS = 2
FRAME_RESIZE_FACTOR = 0.75  # Resize frames for better performance