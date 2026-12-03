

import sys
import os


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import DB_CONFIG
from utils.database import  init_database, db_manager
import pymysql

def create_tables():
    
    
    create_violations_table = """
    CREATE TABLE IF NOT EXISTS violation_records (
        id INT AUTO_INCREMENT PRIMARY KEY,
        violation_id VARCHAR(50) NOT NULL UNIQUE,
        number_plate VARCHAR(20),
        violation_type VARCHAR(50) NOT NULL,
        violation_code VARCHAR(10) NOT NULL,
        description TEXT,
        detection_confidence FLOAT NOT NULL,
        penalty_amount INT DEFAULT 0,
        source_file VARCHAR(255) NOT NULL,
        evidence_file VARCHAR(255),
        cropped_plate VARCHAR(255),
        detection_date DATETIME DEFAULT CURRENT_TIMESTAMP,
        location VARCHAR(100),
        processed BOOLEAN DEFAULT FALSE,
        notes TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
        INDEX idx_violation_id (violation_id),
        INDEX idx_number_plate (number_plate),
        INDEX idx_violation_type (violation_type),
        INDEX idx_detection_date (detection_date)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
    """
    
    create_uploads_table = """
    CREATE TABLE IF NOT EXISTS upload_history (
        id INT AUTO_INCREMENT PRIMARY KEY,
        upload_id VARCHAR(50) NOT NULL UNIQUE,
        file_name VARCHAR(255) NOT NULL,
        file_type VARCHAR(20) NOT NULL,
        file_size INT,
        file_path VARCHAR(255) NOT NULL,
        total_violations INT DEFAULT 0,
        processing_time FLOAT,
        processing_status VARCHAR(20) DEFAULT 'pending',
        error_message TEXT,
        uploaded_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        processed_at DATETIME,
        INDEX idx_upload_id (upload_id),
        INDEX idx_uploaded_at (uploaded_at)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
    """
    
    create_live_sessions_table = """
    CREATE TABLE IF NOT EXISTS live_detection_sessions (
        id INT AUTO_INCREMENT PRIMARY KEY,
        session_id VARCHAR(50) NOT NULL UNIQUE,
        start_time DATETIME DEFAULT CURRENT_TIMESTAMP,
        end_time DATETIME,
        total_frames_processed INT DEFAULT 0,
        total_detections INT DEFAULT 0,
        helmet_detections INT DEFAULT 0,
        no_helmet_detections INT DEFAULT 0,
        INDEX idx_session_id (session_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
    """
    
    try:
        connection = pymysql.connect(
            host=DB_CONFIG['host'],
            user=DB_CONFIG['user'],
            password=DB_CONFIG['password'],
            database=DB_CONFIG['database'],
            port=DB_CONFIG['port']
        )
        
        cursor = connection.cursor()
        
        # Create tables
        print("Creating violation_records table...")
        cursor.execute(create_violations_table)
        
        print("Creating upload_history table...")
        cursor.execute(create_uploads_table)
        
        print("Creating live_detection_sessions table...")
        cursor.execute(create_live_sessions_table)
        
        connection.commit()
        cursor.close()
        connection.close()
        
        print("\n✓ All tables created successfully!")
        return True
        
    except Exception as e:
        print(f"\n✗ Error creating tables: {str(e)}")
        return False


def insert_sample_data():
    
    sample_violations = [
        {
            'violation_id': 'VIO202401150001',
            'number_plate': 'MH 12 AB 1234',
            'violation_type': 'Not Wearing Helmet',
            'violation_code': 'VH001',
            'description': 'Rider detected without helmet on two-wheeler',
            'detection_confidence': 0.92,
            'penalty_amount': 1000,
            'source_file': 'uploads/images/sample1.jpg',
            'location': 'Mumbai-Pune Highway'
        },
        {
            'violation_id': 'VIO202401150002',
            'number_plate': 'KA 01 CD 5678',
            'violation_type': 'Triple Riding',
            'violation_code': 'VH002',
            'description': 'Three persons detected on two-wheeler',
            'detection_confidence': 0.88,
            'penalty_amount': 1000,
            'source_file': 'uploads/images/sample2.jpg',
            'location': 'Bangalore Central'
        },
        {
            'violation_id': 'VIO202401150003',
            'number_plate': 'DL 4C EF 9012',
            'violation_type': 'Jumping Red Light',
            'violation_code': 'VH003',
            'description': 'Vehicle crossed intersection on red signal',
            'detection_confidence': 0.95,
            'penalty_amount': 5000,
            'source_file': 'uploads/videos/sample1.mp4',
            'location': 'Connaught Place, Delhi'
        }
    ]
    
    try:
        connection = pymysql.connect(
            host=DB_CONFIG['host'],
            user=DB_CONFIG['user'],
            password=DB_CONFIG['password'],
            database=DB_CONFIG['database'],
            port=DB_CONFIG['port']
        )
        
        cursor = connection.cursor()
        
        for v in sample_violations:
            insert_query = """
            INSERT INTO violation_records 
            (violation_id, number_plate, violation_type, violation_code, 
             description, detection_confidence, penalty_amount, source_file, location)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            
            cursor.execute(insert_query, (
                v['violation_id'], v['number_plate'], v['violation_type'],
                v['violation_code'], v['description'], v['detection_confidence'],
                v['penalty_amount'], v['source_file'], v['location']
            ))
        
        connection.commit()
        cursor.close()
        connection.close()
        
        print("\n✓ Sample data inserted successfully!")
        return True
        
    except Exception as e:
        print(f"\n✗ Error inserting sample data: {str(e)}")
        return False


def main():
    """Main setup function"""
    print("=" * 60)
    print("Traffic Violation Detection System - Database Setup")
    print("=" * 60)
    print()
    
    # Step 1: Create database
    print("Step 1: Creating database...")
    if create_database_if_not_exists():
        print("✓ Database created/verified successfully!")
    else:
        print("✗ Failed to create database!")
        return False
    
    print()
    
    # Step 2: Create tables
    print("Step 2: Creating tables...")
    if not create_tables():
        return False
    
    print()
    
    # Step 3: Insert sample data (optional)
    print("Step 3: Inserting sample data (optional)...")
    response = input("Do you want to insert sample data for testing? (y/n): ")
    if response.lower() == 'y':
        insert_sample_data()
    
    print()
    print("=" * 60)
    print("Database setup completed successfully!")
    print("=" * 60)
    
    return True


if __name__ == "__main__":
    main()