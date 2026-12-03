"""
Database Handler Module for Traffic Violation Detection System
Handles all MySQL database operations using SQLAlchemy and PyMySQL
Author: AI Traffic System
Version: 1.0.0
"""

import os
import json
from datetime import datetime
from typing import List, Dict, Optional, Any, Tuple
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text, Float, Boolean, ForeignKey, Enum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session, relationship
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
from sqlalchemy.sql import func
import pymysql
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import DB_CONFIG, SQLALCHEMY_DATABASE_URI, VIOLATION_TYPES

Base = declarative_base()


class ViolationRecord(Base):
    """Model for storing traffic violation records"""
    __tablename__ = 'violation_records'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    violation_id = Column(String(50), unique=True, nullable=False, index=True)
    number_plate = Column(String(20), nullable=True, index=True)
    violation_type = Column(String(50), nullable=False, index=True)
    violation_code = Column(String(10), nullable=False)
    description = Column(Text, nullable=True)
    detection_confidence = Column(Float, nullable=False)
    penalty_amount = Column(Integer, default=0)
    
    # File paths
    source_file = Column(String(255), nullable=False)
    evidence_file = Column(String(255), nullable=True)
    cropped_plate = Column(String(255), nullable=True)
    
    # Metadata
    detection_date = Column(DateTime, default=datetime.utcnow, index=True)
    location = Column(String(100), nullable=True)
    processed = Column(Boolean, default=False)
    notes = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self) -> Dict:
        """Convert record to dictionary"""
        return {
            'id': self.id,
            'violation_id': self.violation_id,
            'number_plate': self.number_plate or 'NOT DETECTED',
            'violation_type': self.violation_type,
            'violation_code': self.violation_code,
            'description': self.description,
            'detection_confidence': round(self.detection_confidence * 100, 2),
            'penalty_amount': self.penalty_amount,
            'source_file': self.source_file,
            'evidence_file': self.evidence_file,
            'cropped_plate': self.cropped_plate,
            'detection_date': self.detection_date.strftime('%Y-%m-%d %H:%M:%S') if self.detection_date else None,
            'location': self.location,
            'processed': self.processed,
            'notes': self.notes,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S') if self.updated_at else None
        }


class UploadHistory(Base):
    """Model for tracking upload history"""
    __tablename__ = 'upload_history'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    upload_id = Column(String(50), unique=True, nullable=False, index=True)
    file_name = Column(String(255), nullable=False)
    file_type = Column(String(20), nullable=False)  # 'image' or 'video'
    file_size = Column(Integer, nullable=True)
    file_path = Column(String(255), nullable=False)
    
    # Processing details
    total_violations = Column(Integer, default=0)
    processing_time = Column(Float, nullable=True)  # in seconds
    processing_status = Column(String(20), default='pending')  # pending, processing, completed, failed
    error_message = Column(Text, nullable=True)
    
    # Timestamps
    uploaded_at = Column(DateTime, default=datetime.utcnow, index=True)
    processed_at = Column(DateTime, nullable=True)
    
    # Relationship
    violations = relationship("ViolationRecord", backref="upload", lazy='dynamic')
    
    def to_dict(self) -> Dict:
        """Convert upload record to dictionary"""
        return {
            'id': self.id,
            'upload_id': self.upload_id,
            'file_name': self.file_name,
            'file_type': self.file_type,
            'file_size': self.file_size,
            'file_path': self.file_path,
            'total_violations': self.total_violations,
            'processing_time': round(self.processing_time, 2) if self.processing_time else None,
            'processing_status': self.processing_status,
            'error_message': self.error_message,
            'uploaded_at': self.uploaded_at.strftime('%Y-%m-%d %H:%M:%S') if self.uploaded_at else None,
            'processed_at': self.processed_at.strftime('%Y-%m-%d %H:%M:%S') if self.processed_at else None
        }


class LiveDetectionSession(Base):
    """Model for live detection sessions"""
    __tablename__ = 'live_detection_sessions'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(50), unique=True, nullable=False, index=True)
    start_time = Column(DateTime, default=datetime.utcnow)
    end_time = Column(DateTime, nullable=True)
    total_frames_processed = Column(Integer, default=0)
    total_detections = Column(Integer, default=0)
    helmet_detections = Column(Integer, default=0)
    no_helmet_detections = Column(Integer, default=0)
    
    def to_dict(self) -> Dict:
        """Convert session to dictionary"""
        return {
            'id': self.id,
            'session_id': self.session_id,
            'start_time': self.start_time.strftime('%Y-%m-%d %H:%M:%S') if self.start_time else None,
            'end_time': self.end_time.strftime('%Y-%m-%d %H:%M:%S') if self.end_time else None,
            'total_frames_processed': self.total_frames_processed,
            'total_detections': self.total_detections,
            'helmet_detections': self.helmet_detections,
            'no_helmet_detections': self.no_helmet_detections
        }


class DatabaseManager:
    """Main database manager class for handling all database operations"""
    
    def __init__(self, database_uri: str = None):
        """Initialize database connection"""
        self.database_uri = database_uri or SQLALCHEMY_DATABASE_URI
        self.engine = None
        self.SessionLocal = None
        self._initialized = False
        
    def initialize(self) -> bool:
        """Initialize database connection and create tables"""
        try:
            # Create engine with connection pool settings
            self.engine = create_engine(
                self.database_uri,
                pool_size=5,
                max_overflow=10,
                pool_pre_ping=True,
                pool_recycle=3600,
                echo=False
            )
            
            # Create session factory
            self.SessionLocal = sessionmaker(
                autocommit=False,
                autoflush=False,
                bind=self.engine
            )
            
            # Create all tables
            Base.metadata.create_all(bind=self.engine)
            self._initialized = True
            return True
            
        except SQLAlchemyError as e:
            print(f"Database initialization error: {str(e)}")
            return False
    
    def get_session(self) -> Session:
        """Get a new database session"""
        if not self._initialized:
            self.initialize()
        return self.SessionLocal()
    
    def close_session(self, session: Session):
        """Close database session"""
        if session:
            session.close()
    
    def create_violation_record(self, violation_data: Dict) -> Tuple[bool, Optional[str]]:
        """Create a new violation record in the database"""
        session = None
        try:
            session = self.get_session()
            
            # Generate violation ID
            violation_id = f"VIO{datetime.now().strftime('%Y%m%d%H%M%S')}{violation_data.get('id_suffix', '')}"
            
            # Get violation type details
            v_type = violation_data.get('violation_type', 'NO_HELMET')
            violation_info = VIOLATION_TYPES.get(v_type, VIOLATION_TYPES['NO_HELMET'])
            
            record = ViolationRecord(
                violation_id=violation_id,
                number_plate=violation_data.get('number_plate'),
                violation_type=violation_info['name'],
                violation_code=violation_info['code'],
                description=violation_data.get('description', violation_info['description']),
                detection_confidence=violation_data.get('confidence', 0.0),
                penalty_amount=violation_info['penalty_amount'],
                source_file=violation_data.get('source_file', ''),
                evidence_file=violation_data.get('evidence_file'),
                cropped_plate=violation_data.get('cropped_plate'),
                location=violation_data.get('location')
            )
            
            session.add(record)
            session.commit()
            return True, violation_id
            
        except IntegrityError as e:
            session.rollback()
            print(f"Integrity error creating violation: {str(e)}")
            return False, None
        except SQLAlchemyError as e:
            if session:
                session.rollback()
            print(f"Database error creating violation: {str(e)}")
            return False, None
        finally:
            self.close_session(session)
    
    def get_violations(self, filters: Dict = None, page: int = 1, per_page: int = 20) -> Dict:
        """Get paginated violation records with optional filters"""
        session = None
        try:
            session = self.get_session()
            query = session.query(ViolationRecord)
            
            # Apply filters
            if filters:
                if filters.get('violation_type'):
                    query = query.filter(ViolationRecord.violation_type == filters['violation_type'])
                if filters.get('number_plate'):
                    query = query.filter(ViolationRecord.number_plate.like(f"%{filters['number_plate']}%"))
                if filters.get('date_from'):
                    query = query.filter(ViolationRecord.detection_date >= filters['date_from'])
                if filters.get('date_to'):
                    query = query.filter(ViolationRecord.detection_date <= filters['date_to'])
                if filters.get('processed') is not None:
                    query = query.filter(ViolationRecord.processed == filters['processed'])
            
            # Get total count
            total = query.count()
            
            # Apply pagination
            records = query.order_by(ViolationRecord.detection_date.desc()) \
                          .offset((page - 1) * per_page) \
                          .limit(per_page) \
                          .all()
            
            return {
                'success': True,
                'data': [r.to_dict() for r in records],
                'pagination': {
                    'page': page,
                    'per_page': per_page,
                    'total': total,
                    'pages': (total + per_page - 1) // per_page
                }
            }
            
        except SQLAlchemyError as e:
            print(f"Database error fetching violations: {str(e)}")
            return {'success': False, 'error': str(e), 'data': []}
        finally:
            self.close_session(session)
    
    def get_violation_by_id(self, violation_id: str) -> Optional[Dict]:
        """Get a specific violation record by ID"""
        session = None
        try:
            session = self.get_session()
            record = session.query(ViolationRecord).filter(
                ViolationRecord.violation_id == violation_id
            ).first()
            return record.to_dict() if record else None
        except SQLAlchemyError as e:
            print(f"Database error fetching violation: {str(e)}")
            return None
        finally:
            self.close_session(session)
    
    def update_violation(self, violation_id: str, update_data: Dict) -> bool:
        """Update a violation record"""
        session = None
        try:
            session = self.get_session()
            record = session.query(ViolationRecord).filter(
                ViolationRecord.violation_id == violation_id
            ).first()
            
            if record:
                for key, value in update_data.items():
                    if hasattr(record, key):
                        setattr(record, key, value)
                session.commit()
                return True
            return False
        except SQLAlchemyError as e:
            if session:
                session.rollback()
            print(f"Database error updating violation: {str(e)}")
            return False
        finally:
            self.close_session(session)
    
    def delete_violation(self, violation_id: str) -> bool:
        """Delete a violation record"""
        session = None
        try:
            session = self.get_session()
            record = session.query(ViolationRecord).filter(
                ViolationRecord.violation_id == violation_id
            ).first()
            
            if record:
                session.delete(record)
                session.commit()
                return True
            return False
        except SQLAlchemyError as e:
            if session:
                session.rollback()
            print(f"Database error deleting violation: {str(e)}")
            return False
        finally:
            self.close_session(session)
    
    def create_upload_record(self, upload_data: Dict) -> Tuple[bool, Optional[str]]:
        """Create a new upload record"""
        session = None
        try:
            session = self.get_session()
            upload_id = f"UP{datetime.now().strftime('%Y%m%d%H%M%S')}"
            
            record = UploadHistory(
                upload_id=upload_id,
                file_name=upload_data.get('file_name'),
                file_type=upload_data.get('file_type'),
                file_size=upload_data.get('file_size'),
                file_path=upload_data.get('file_path'),
                processing_status='pending'
            )
            
            session.add(record)
            session.commit()
            return True, upload_id
        except SQLAlchemyError as e:
            if session:
                session.rollback()
            print(f"Database error creating upload: {str(e)}")
            return False, None
        finally:
            self.close_session(session)
    
    def update_upload_status(self, upload_id: str, status: str, violations_count: int = 0, 
                            processing_time: float = None, error: str = None) -> bool:
        """Update upload processing status"""
        session = None
        try:
            session = self.get_session()
            record = session.query(UploadHistory).filter(
                UploadHistory.upload_id == upload_id
            ).first()
            
            if record:
                record.processing_status = status
                record.total_violations = violations_count
                if processing_time:
                    record.processing_time = processing_time
                if error:
                    record.error_message = error
                if status == 'completed':
                    record.processed_at = datetime.utcnow()
                session.commit()
                return True
            return False
        except SQLAlchemyError as e:
            if session:
                session.rollback()
            print(f"Database error updating upload: {str(e)}")
            return False
        finally:
            self.close_session(session)
    
    def get_upload_history(self, page: int = 1, per_page: int = 20) -> Dict:
        """Get paginated upload history"""
        session = None
        try:
            session = self.get_session()
            query = session.query(UploadHistory)
            
            total = query.count()
            records = query.order_by(UploadHistory.uploaded_at.desc()) \
                         .offset((page - 1) * per_page) \
                         .limit(per_page) \
                         .all()
            
            return {
                'success': True,
                'data': [r.to_dict() for r in records],
                'pagination': {
                    'page': page,
                    'per_page': per_page,
                    'total': total,
                    'pages': (total + per_page - 1) // per_page
                }
            }
        except SQLAlchemyError as e:
            print(f"Database error fetching uploads: {str(e)}")
            return {'success': False, 'error': str(e), 'data': []}
        finally:
            self.close_session(session)
    
    def get_statistics(self, days: int = 30) -> Dict:
        """Get violation statistics for dashboard"""
        session = None
        try:
            session = self.get_session()
            from datetime import timedelta
            start_date = datetime.utcnow() - timedelta(days=days)
            
            # Total violations in period
            total_violations = session.query(ViolationRecord).filter(
                ViolationRecord.detection_date >= start_date
            ).count()
            
            # Violations by type
            from sqlalchemy import func
            by_type = session.query(
                ViolationRecord.violation_type,
                func.count(ViolationRecord.id).label('count')
            ).filter(
                ViolationRecord.detection_date >= start_date
            ).group_by(ViolationRecord.violation_type).all()
            
            # Recent uploads
            total_uploads = session.query(UploadHistory).filter(
                UploadHistory.uploaded_at >= start_date
            ).count()
            
            return {
                'success': True,
                'data': {
                    'period_days': days,
                    'total_violations': total_violations,
                    'total_uploads': total_uploads,
                    'violations_by_type': [{'type': t, 'count': c} for t, c in by_type]
                }
            }
        except SQLAlchemyError as e:
            print(f"Database error fetching statistics: {str(e)}")
            return {'success': False, 'error': str(e), 'data': {}}
        finally:
            self.close_session(session)
    
    def create_live_session(self) -> str:
        """Create a new live detection session"""
        session = None
        try:
            session = self.get_session()
            session_id = f"LIVE{datetime.now().strftime('%Y%m%d%H%M%S')}"
            
            live_session = LiveDetectionSession(session_id=session_id)
            session.add(live_session)
            session.commit()
            return session_id
        except SQLAlchemyError as e:
            if session:
                session.rollback()
            print(f"Database error creating live session: {str(e)}")
            return None
        finally:
            self.close_session(session)
    
    def update_live_session(self, session_id: str, stats: Dict) -> bool:
        """Update live session statistics"""
        session = None
        try:
            session = self.get_session()
            record = session.query(LiveDetectionSession).filter(
                LiveDetectionSession.session_id == session_id
            ).first()
            
            if record:
                record.total_frames_processed = stats.get('frames', 0)
                record.total_detections = stats.get('total', 0)
                record.helmet_detections = stats.get('helmet', 0)
                record.no_helmet_detections = stats.get('no_helmet', 0)
                if stats.get('ended'):
                    record.end_time = datetime.utcnow()
                session.commit()
                return True
            return False
        except SQLAlchemyError as e:
            if session:
                session.rollback()
            print(f"Database error updating live session: {str(e)}")
            return False
        finally:
            self.close_session(session)


# Global database manager instance
db_manager = DatabaseManager()


def init_database() -> bool:
    """Initialize the database connection"""
    return db_manager.initialize()


def create_database_if_not_exists():
    """Create the database if it doesn't exist"""
    try:
        connection = pymysql.connect(
            host=DB_CONFIG['host'],
            user=DB_CONFIG['user'],
            password=DB_CONFIG['password'],
            port=DB_CONFIG['port']
        )
        cursor = connection.cursor()
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_CONFIG['database']} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        cursor.close()
        connection.close()
        return True
    except Exception as e:
        print(f"Error creating database: {str(e)}")
        return False


if __name__ == "__main__":
    # Test database connection
    create_database_if_not_exists()
    if init_database():
        print("Database initialized successfully!")
    else:
        print("Failed to initialize database!")