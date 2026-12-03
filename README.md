# Traffic Violation Detection System

## AI-Powered Traffic Violation Detection for Indian Roads

A comprehensive web-based system that uses YOLO11 for real-time detection of traffic violations including helmet compliance, triple riding, red light jumping, and more. Designed specifically for Indian road conditions and number plate formats.

---

## Features

### Live Detection
- Real-time helmet detection from camera feed
- Green bounding boxes for compliant riders (with helmet)
- Red bounding boxes for violations (without helmet)
- Live statistics and detection log
- Optimized for low-end systems (8GB RAM, Intel i3)

### Upload Analysis
- **Image Upload**: Analyze static images for violations
- **Video Upload**: Process video files with frame-by-frame analysis
- Automatic number plate extraction using OCR
- Evidence capture and storage
- Violation reporting with confidence scores

### Violation Types Detected
1. **No Helmet** - Riders without helmets (₹1,000 penalty)
2. **Triple Riding** - More than 2 persons on two-wheeler (₹1,000 penalty)
3. **Red Light Jump** - Signal violation (₹5,000 penalty)
4. **Footpath Driving** - Two-wheeler on footpath (₹500 penalty)
5. **No Number Plate** - Missing or invalid plate (₹1,000 penalty)
6. **Wrong Side Driving** - Wrong direction (₹500 penalty)

### Reports Dashboard
- Paginated violation records
- Filter by violation type, number plate, date range
- Export to CSV
- View evidence images
- Statistics and analytics

---

## System Requirements

### Minimum Requirements
- Python 3.8+
- 8GB RAM
- Intel i3 or equivalent processor
- 10GB free disk space
- XAMPP MySQL (or any MySQL server)

### Recommended Requirements
- Python 3.11+
- 16GB RAM
- Intel i5/i7 or equivalent
- NVIDIA GPU (for faster detection)
- SSD storage

---

## Installation

### Step 1: Install XAMPP
1. Download XAMPP from https://www.apachefriends.org/
2. Install and start MySQL service
3. Verify MySQL is running on port 3306

### Step 2: Clone/Download Project
```bash
cd /path/to/your/workspace
# Project folder: traffic_violation_system
```

### Step 3: Create Virtual Environment
```bash
cd traffic_violation_system
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

### Step 4: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 5: Configure Database
Edit `config.py` if needed to match your MySQL settings:
```python
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '',  # Default XAMPP has no password
    'database': 'traffic_violation_db',
    'port': 3306
}
```

### Step 6: Initialize Database
```bash
python setup_database.py
```

### Step 7: Download YOLO Models
The system will automatically download YOLO11 models on first run. For custom models:
1. Place helmet detection model at: `models/yolo_weights/helmet_detection.pt`
2. Place number plate model at: `models/yolo_weights/number_plate.pt`

### Step 8: Run the Application
```bash
python app.py
```

Access the application at: http://localhost:5000

---

## Project Structure

```
traffic_violation_system/
├── app.py                    # Main Flask application (500+ lines)
├── config.py                 # Configuration settings
├── requirements.txt          # Python dependencies
├── setup_database.py         # Database initialization script
├── README.md                 # This file
│
├── models/                   # Detection models
│   ├── detector.py          # Main traffic violation detector
│   ├── helmet_detector.py   # Helmet detection module
│   ├── plate_extractor.py   # Number plate extraction & OCR
│   └── yolo_weights/        # YOLO model weights folder
│
├── utils/                    # Utility modules
│   ├── database.py          # Database operations
│   ├── file_handler.py      # File management
│   └── validators.py        # Input validation
│
├── static/                   # Static files
│   ├── css/
│   │   └── style.css        # Main stylesheet
│   └── js/
│       ├── main.js          # Core JavaScript
│       ├── live.js          # Live detection module
│       ├── upload.js        # Upload module
│       └── reports.js       # Reports module
│
├── templates/                # HTML templates
│   └── index.html           # Main SPA template
│
└── static/uploads/          # Upload storage
    ├── images/              # Uploaded images
    ├── videos/              # Uploaded videos
    └── evidence/            # Evidence captures
```

---

## API Endpoints

### Live Detection
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/live/start` | Start detection session |
| POST | `/api/v1/live/detect` | Process frame for detection |
| POST | `/api/v1/live/end` | End detection session |

### Upload
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/upload/image` | Upload and analyze image |
| POST | `/api/v1/upload/video` | Upload and analyze video |

### Reports
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/reports/violations` | Get paginated violations |
| GET | `/api/v1/reports/violations/<id>` | Get violation details |
| PUT | `/api/v1/reports/violations/<id>` | Update violation |
| DELETE | `/api/v1/reports/violations/<id>` | Delete violation |
| GET | `/api/v1/reports/statistics` | Get dashboard statistics |
| GET | `/api/v1/reports/uploads` | Get upload history |

### Export
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/export/violations` | Export violations as CSV |

---

## Usage Guide

### Live Detection
1. Navigate to "Live Detection" tab
2. Click "Start Camera"
3. Allow browser camera permissions
4. Point camera at traffic
5. View real-time detection results
6. Green boxes = Helmet detected
7. Red boxes = No helmet (violation)

### Upload Analysis
1. Navigate to "Upload" tab
2. Select Image or Video tab
3. Drag & drop file or click to browse
4. Click "Analyze" button
5. Wait for processing
6. View results and violations

### Reports
1. Navigate to "Reports" tab
2. Use filters to narrow results
3. Click on violation ID for details
4. View evidence images
5. Export data as CSV

---

## Configuration Options

### Detection Settings (config.py)
```python
# Detection confidence thresholds
DETECTION_CONFIDENCE = 0.45
HELMET_CONFIDENCE = 0.50
PLATE_CONFIDENCE = 0.60

# Video processing
VIDEO_FRAME_SKIP = 5  # Process every 5th frame

# Low-end system optimization
LOW_END_SYSTEM = True
FRAME_RESIZE_FACTOR = 0.75
```

### Database Settings
```python
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '',
    'database': 'traffic_violation_db',
    'port': 3306
}
```

---

## Indian Number Plate Support

The system supports all Indian number plate formats:
- **New Format**: MH 12 AB 1234
- **Old Format**: MH 12 A 1234
- **BH Series**: 12BH2345AB
- **Special Vehicles**: DEFENCE, DIPLOMATIC

All 36 state codes are recognized:
AP, AR, AS, BR, CG, CH, DD, DL, DN, GA, GJ, HP, HR, JH, JK, KA, KL, LD, MH, ML, MN, MP, MZ, NL, OD, PB, PY, RJ, SK, TN, TR, TS, UK, UP, WB, AN

---

## Performance Optimization

For systems with 8GB RAM and Intel i3:
1. Set `LOW_END_SYSTEM = True` in config.py
2. Reduce `FRAME_RESIZE_FACTOR` to 0.5 for faster processing
3. Increase `VIDEO_FRAME_SKIP` to 10 for video analysis
4. Close other applications while running

---

## Troubleshooting

### Camera not working
- Ensure browser has camera permissions
- Try different browser (Chrome recommended)
- Check if another app is using camera

### Database connection error
- Verify XAMPP MySQL is running
- Check credentials in config.py
- Run setup_database.py again

### Slow detection
- Enable LOW_END_SYSTEM mode
- Reduce frame resolution
- Increase frame skip rate

### OCR not reading plates
- Ensure good image quality
- Check lighting conditions
- Plates should be clearly visible

---

## License

This project is for educational and research purposes.

---

## Credits

- YOLO11 by Ultralytics
- OpenCV for image processing
- Flask web framework
- EasyOCR for number plate reading

---

## Support

For issues and feature requests, please create an issue in the project repository.