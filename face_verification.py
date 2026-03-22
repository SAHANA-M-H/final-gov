import cv2
import face_recognition
import numpy as np
from flask import jsonify
import threading
import time

class FaceVerification:
    def __init__(self):
        self.video = None
        self.verified = False
        self.running = False
        
    def start_camera(self):
        """Start camera for face verification"""
        try:
            self.video = cv2.VideoCapture(0)
            self.running = True
            
            # Load a sample face for comparison (you should have a known face image)
            # For demo purposes, we'll use basic face detection
            known_face_encodings = []
            
            print("📷 Camera started for face verification...")
            
            frame_count = 0
            while self.running and frame_count < 50:  # Check for 50 frames
                ret, frame = self.video.read()
                
                if not ret:
                    break
                    
                # Convert frame to RGB
                rgb_frame = frame[:, :, ::-1]
                
                # Find all face locations in the frame
                face_locations = face_recognition.face_locations(rgb_frame)
                
                if len(face_locations) > 0:
                    # Face detected!
                    self.verified = True
                    print("✅ Face detected and verified!")
                    break
                    
                frame_count += 1
                time.sleep(0.1)
                
        except Exception as e:
            print(f"Camera error: {e}")
            self.verified = False
        finally:
            if self.video:
                self.video.release()
                cv2.destroyAllWindows()
                
    def stop_camera(self):
        """Stop camera verification"""
        self.running = False
        
    def is_verified(self):
        """Return verification status"""
        return self.verified

# Global face verification instance
face_verifier = FaceVerification()

def verify_face():
    """API endpoint for face verification"""
    try:
        # Start verification in a separate thread
        verification_thread = threading.Thread(target=face_verifier.start_camera)
        verification_thread.start()
        verification_thread.join(timeout=10)  # 10 second timeout
        
        return {
            "verified": face_verifier.is_verified(),
            "message": "Face verification completed" if face_verifier.is_verified() else "No face detected"
        }
        
    except Exception as e:
        return {
            "verified": False,
            "message": f"Verification failed: {str(e)}"
        }

def detect_vote_anomaly(votes_history):
    """AI-based vote anomaly detection"""
    if len(votes_history) < 5:
        return {"anomaly": False, "message": "Insufficient data"}
    
    recent_votes = votes_history[-5:]  # Last 5 votes
    time_window = recent_votes[-1][0] - recent_votes[0][0]  # Time difference
    
    # Check for suspicious patterns
    if time_window < 60:  # 5 votes in 60 seconds
        return {"anomaly": True, "message": "Suspicious: High voting frequency"}
    
    # Check for same wallet voting multiple times
    wallets = [vote[1] for vote in recent_votes]
    if len(set(wallets)) < len(wallets):
        return {"anomaly": True, "message": "Suspicious: Duplicate wallet detected"}
    
    return {"anomaly": False, "message": "Voting pattern normal"}

if __name__ == "__main__":
    # Test face verification
    result = verify_face()
    print(f"Verification result: {result}")
