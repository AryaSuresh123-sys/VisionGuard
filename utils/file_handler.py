"""
File Handler Module for Traffic Violation Detection System
Handles file operations, uploads, and evidence management
Author: AI Traffic System
Version: 1.0.0
"""

import os
import uuid
import hashlib
import shutil
from datetime import datetime
from typing import Tuple, Optional, Dict, List
from pathlib import Path
from werkzeug.utils import secure_filename
import cv2
import numpy as np
from PIL import Image
import json

# Import configuration
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import (
    UPLOAD_FOLDER, IMAGE_FOLDER, VIDEO_FOLDER, EVIDENCE_FOLDER,
    ALLOWED_IMAGE_EXTENSIONS, ALLOWED_VIDEO_EXTENSIONS,
    MAX_CONTENT_LENGTH, EVIDENCE_IMAGE_QUALITY
)


class FileHandler:
    """Handles all file operations for the traffic violation system"""
    
    def __init__(self, base_upload_folder: str = None):
        """Initialize file handler with upload directories"""
        self.base_folder = base_upload_folder or UPLOAD_FOLDER
        self.image_folder = os.path.join(self.base_folder, 'images')
        self.video_folder = os.path.join(self.base_folder, 'videos')
        self.evidence_folder = os.path.join(self.base_folder, 'evidence')
        
        # Ensure directories exist
        self._ensure_directories()
    
    def _ensure_directories(self):
        """Create necessary directories if they don't exist"""
        for folder in [self.image_folder, self.video_folder, self.evidence_folder]:
            os.makedirs(folder, exist_ok=True)
    
    def allowed_file(self, filename: str, file_type: str = 'all') -> bool:
        """Check if file extension is allowed"""
        if '.' not in filename:
            return False
        
        extension = filename.rsplit('.', 1)[1].lower()
        
        if file_type == 'image':
            return extension in ALLOWED_IMAGE_EXTENSIONS
        elif file_type == 'video':
            return extension in ALLOWED_VIDEO_EXTENSIONS
        else:
            return extension in ALLOWED_IMAGE_EXTENSIONS or extension in ALLOWED_VIDEO_EXTENSIONS
    
    def get_file_type(self, filename: str) -> Optional[str]:
        """Determine if file is image or video"""
        if '.' not in filename:
            return None
        
        extension = filename.rsplit('.', 1)[1].lower()
        
        if extension in ALLOWED_IMAGE_EXTENSIONS:
            return 'image'
        elif extension in ALLOWED_VIDEO_EXTENSIONS:
            return 'video'
        return None
    
    def generate_unique_filename(self, original_filename: str, prefix: str = '') -> str:
        """Generate a unique filename while preserving extension"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        unique_id = uuid.uuid4().hex[:8]
        
        if '.' in original_filename:
            name, ext = original_filename.rsplit('.', 1)
            secure_name = secure_filename(name)[:50]  # Limit name length
            ext = ext.lower()
        else:
            secure_name = 'file'
            ext = 'dat'
        
        if prefix:
            return f"{prefix}_{timestamp}_{unique_id}.{ext}"
        return f"{secure_name}_{timestamp}_{unique_id}.{ext}"
    
    def save_uploaded_file(self, file, category: str = 'image') -> Tuple[bool, Dict]:
        """Save an uploaded file to the appropriate directory"""
        try:
            if not file or file.filename == '':
                return False, {'error': 'No file provided'}
            
            if not self.allowed_file(file.filename, category):
                return False, {'error': f'File type not allowed for {category}'}
            
            # Generate unique filename
            filename = self.generate_unique_filename(file.filename)
            
            # Determine target directory
            if category == 'image':
                target_dir = self.image_folder
            elif category == 'video':
                target_dir = self.video_folder
            else:
                target_dir = self.base_folder
            
            filepath = os.path.join(target_dir, filename)
            
            # Save file
            file.save(filepath)
            
            # Get file info
            file_size = os.path.getsize(filepath)
            file_hash = self._calculate_file_hash(filepath)
            
            return True, {
                'filename': filename,
                'filepath': filepath,
                'relative_path': os.path.relpath(filepath, self.base_folder),
                'file_size': file_size,
                'file_hash': file_hash,
                'category': category
            }
            
        except Exception as e:
            return False, {'error': str(e)}
    
    def _calculate_file_hash(self, filepath: str) -> str:
        """Calculate MD5 hash of a file"""
        hash_md5 = hashlib.md5()
        with open(filepath, 'rb') as f:
            for chunk in iter(lambda: f.read(4096), b''):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    
    def delete_file(self, filepath: str) -> bool:
        """Delete a file if it exists"""
        try:
            if os.path.exists(filepath):
                os.remove(filepath)
                return True
            return False
        except Exception as e:
            print(f"Error deleting file {filepath}: {str(e)}")
            return False
    
    def save_evidence_image(self, image: np.ndarray, violation_id: str, 
                           evidence_type: str = 'full') -> Tuple[bool, Dict]:
        """Save an evidence image (cropped violation or full frame)"""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"{violation_id}_{evidence_type}_{timestamp}.jpg"
            filepath = os.path.join(self.evidence_folder, filename)
            
            # Ensure image is in correct format
            if isinstance(image, np.ndarray):
                if image.dtype != np.uint8:
                    image = (image * 255).astype(np.uint8)
                
                # Handle color channels
                if len(image.shape) == 3 and image.shape[2] == 3:
                    image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
                else:
                    image_rgb = image
                
                # Save using PIL for better quality
                pil_image = Image.fromarray(image_rgb)
                pil_image.save(filepath, 'JPEG', quality=EVIDENCE_IMAGE_QUALITY)
            else:
                cv2.imwrite(filepath, image, [cv2.IMWRITE_JPEG_QUALITY, EVIDENCE_IMAGE_QUALITY])
            
            return True, {
                'filename': filename,
                'filepath': filepath,
                'relative_path': os.path.relpath(filepath, self.base_folder)
            }
            
        except Exception as e:
            return False, {'error': str(e)}
    
    def save_cropped_plate(self, plate_image: np.ndarray, violation_id: str) -> Tuple[bool, Dict]:
        """Save a cropped number plate image"""
        return self.save_evidence_image(plate_image, violation_id, 'plate')
    
    def extract_frame_from_video(self, video_path: str, frame_number: int = 0) -> Tuple[bool, np.ndarray]:
        """Extract a specific frame from a video file"""
        try:
            cap = cv2.VideoCapture(video_path)
            
            if not cap.isOpened():
                return False, None
            
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            
            if frame_number >= total_frames:
                frame_number = total_frames - 1
            
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_number)
            ret, frame = cap.read()
            cap.release()
            
            if ret:
                return True, frame
            return False, None
            
        except Exception as e:
            print(f"Error extracting frame from video: {str(e)}")
            return False, None
    
    def get_video_info(self, video_path: str) -> Dict:
        """Get video metadata"""
        try:
            cap = cv2.VideoCapture(video_path)
            
            if not cap.isOpened():
                return {'error': 'Cannot open video file'}
            
            info = {
                'fps': int(cap.get(cv2.CAP_PROP_FPS)),
                'width': int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
                'height': int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
                'total_frames': int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
                'duration_seconds': int(cap.get(cv2.CAP_PROP_FRAME_COUNT) / cap.get(cv2.CAP_PROP_FPS)),
                'file_size': os.path.getsize(video_path) if os.path.exists(video_path) else 0
            }
            
            cap.release()
            return info
            
        except Exception as e:
            return {'error': str(e)}
    
    def create_video_thumbnail(self, video_path: str, output_folder: str = None) -> Tuple[bool, str]:
        """Create a thumbnail image from a video"""
        try:
            success, frame = self.extract_frame_from_video(video_path, 0)
            
            if not success or frame is None:
                return False, None
            
            # Resize thumbnail
            thumbnail = cv2.resize(frame, (320, 180))
            
            # Save thumbnail
            output_folder = output_folder or self.evidence_folder
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"thumb_{timestamp}.jpg"
            filepath = os.path.join(output_folder, filename)
            
            cv2.imwrite(filepath, thumbnail, [cv2.IMWRITE_JPEG_QUALITY, 85])
            
            return True, filepath
            
        except Exception as e:
            print(f"Error creating video thumbnail: {str(e)}")
            return False, None
    
    def get_file_info(self, filepath: str) -> Dict:
        """Get file information"""
        try:
            if not os.path.exists(filepath):
                return {'error': 'File not found'}
            
            stat = os.stat(filepath)
            
            return {
                'filepath': filepath,
                'filename': os.path.basename(filepath),
                'size': stat.st_size,
                'created': datetime.fromtimestamp(stat.st_ctime).isoformat(),
                'modified': datetime.fromtimestamp(stat.st_mtime).isoformat(),
                'type': self.get_file_type(filepath)
            }
        except Exception as e:
            return {'error': str(e)}
    
    def cleanup_old_files(self, days: int = 30, folder: str = None) -> Dict:
        """Clean up files older than specified days"""
        try:
            folder = folder or self.evidence_folder
            cutoff_time = datetime.now().timestamp() - (days * 24 * 60 * 60)
            
            deleted_files = []
            total_freed = 0
            
            for filename in os.listdir(folder):
                filepath = os.path.join(folder, filename)
                
                if os.path.isfile(filepath):
                    if os.path.getmtime(filepath) < cutoff_time:
                        file_size = os.path.getsize(filepath)
                        os.remove(filepath)
                        deleted_files.append(filename)
                        total_freed += file_size
            
            return {
                'deleted_count': len(deleted_files),
                'deleted_files': deleted_files,
                'freed_bytes': total_freed
            }
            
        except Exception as e:
            return {'error': str(e)}
    
    def copy_file_to_evidence(self, source_path: str, violation_id: str, 
                             file_type: str = 'evidence') -> Tuple[bool, str]:
        """Copy a file to the evidence folder"""
        try:
            if not os.path.exists(source_path):
                return False, None
            
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            ext = os.path.splitext(source_path)[1]
            filename = f"{violation_id}_{file_type}_{timestamp}{ext}"
            dest_path = os.path.join(self.evidence_folder, filename)
            
            shutil.copy2(source_path, dest_path)
            
            return True, dest_path
            
        except Exception as e:
            print(f"Error copying file: {str(e)}")
            return False, None
    
    def resize_image_for_processing(self, image: np.ndarray, max_dimension: int = 1280) -> np.ndarray:
        """Resize image while maintaining aspect ratio"""
        h, w = image.shape[:2]
        
        if max(h, w) <= max_dimension:
            return image
        
        if w > h:
            new_w = max_dimension
            new_h = int(h * (max_dimension / w))
        else:
            new_h = max_dimension
            new_w = int(w * (max_dimension / h))
        
        return cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_AREA)
    
    def validate_image_file(self, filepath: str) -> Tuple[bool, str]:
        """Validate that an image file is readable and not corrupted"""
        try:
            img = cv2.imread(filepath)
            if img is None:
                return False, "Cannot read image file"
            
            if img.size == 0:
                return False, "Image has zero size"
            
            if img.shape[0] < 10 or img.shape[1] < 10:
                return False, "Image dimensions too small"
            
            return True, "Valid image"
            
        except Exception as e:
            return False, str(e)
    
    def validate_video_file(self, filepath: str) -> Tuple[bool, str]:
        """Validate that a video file is readable"""
        try:
            cap = cv2.VideoCapture(filepath)
            
            if not cap.isOpened():
                return False, "Cannot open video file"
            
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            cap.release()
            
            if total_frames == 0:
                return False, "Video has no frames"
            
            return True, "Valid video"
            
        except Exception as e:
            return False, str(e)


class EvidenceManager:
    """Manages evidence collection and organization"""
    
    def __init__(self, file_handler: FileHandler = None):
        """Initialize evidence manager"""
        self.file_handler = file_handler or FileHandler()
    
    def create_evidence_package(self, violation_data: Dict, 
                                detection_result: Dict) -> Dict:
        """Create a complete evidence package for a violation"""
        try:
            violation_id = violation_data.get('violation_id', str(uuid.uuid4()))
            
            evidence_package = {
                'violation_id': violation_id,
                'timestamp': datetime.now().isoformat(),
                'violation_type': violation_data.get('violation_type'),
                'confidence': violation_data.get('confidence'),
                'files': {}
            }
            
            # Save main evidence image
            if 'frame' in detection_result:
                success, result = self.file_handler.save_evidence_image(
                    detection_result['frame'],
                    violation_id,
                    'full'
                )
                if success:
                    evidence_package['files']['full_frame'] = result['filepath']
            
            # Save cropped vehicle/violation
            if 'cropped_violation' in detection_result:
                success, result = self.file_handler.save_evidence_image(
                    detection_result['cropped_violation'],
                    violation_id,
                    'cropped'
                )
                if success:
                    evidence_package['files']['cropped'] = result['filepath']
            
            # Save number plate crop
            if 'plate_crop' in detection_result:
                success, result = self.file_handler.save_cropped_plate(
                    detection_result['plate_crop'],
                    violation_id
                )
                if success:
                    evidence_package['files']['plate'] = result['filepath']
            
            return evidence_package
            
        except Exception as e:
            return {'error': str(e)}
    
    def organize_evidence_folder(self):
        """Organize evidence files into subfolders by date"""
        evidence_dir = self.file_handler.evidence_folder
        
        try:
            for filename in os.listdir(evidence_dir):
                filepath = os.path.join(evidence_dir, filename)
                
                if os.path.isfile(filepath):
                    # Get file date
                    mtime = os.path.getmtime(filepath)
                    file_date = datetime.fromtimestamp(mtime)
                    date_folder = file_date.strftime('%Y-%m-%d')
                    
                    # Create date folder
                    dest_folder = os.path.join(evidence_dir, date_folder)
                    os.makedirs(dest_folder, exist_ok=True)
                    
                    # Move file
                    dest_path = os.path.join(dest_folder, filename)
                    if not os.path.exists(dest_path):
                        shutil.move(filepath, dest_path)
            
            return True
            
        except Exception as e:
            print(f"Error organizing evidence: {str(e)}")
            return False


# Global file handler instance
file_handler = FileHandler()
evidence_manager = EvidenceManager(file_handler)


if __name__ == "__main__":
    # Test file handler
    print("File Handler initialized successfully!")
    print(f"Image folder: {file_handler.image_folder}")
    print(f"Video folder: {file_handler.video_folder}")
    print(f"Evidence folder: {file_handler.evidence_folder}")