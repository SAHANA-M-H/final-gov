import time
import random
import hashlib

def verify_face():
    """
    Simulated face verification for demo purposes.
    In production, this would use actual camera and face recognition.
    """
    print("📷 Starting face verification...")
    
    # Simulate camera processing time
    time.sleep(2)
    
    # Simulate face detection with high success rate
    success = random.choice([True, True, True, True, False])  # 80% success rate
    
    if success:
        print("✅ Face verified successfully!")
        return {
            "verified": True,
            "message": "Face verification completed successfully",
            "confidence": round(random.uniform(0.85, 0.99), 2),
            "timestamp": time.time()
        }
    else:
        print("❌ Face not detected")
        return {
            "verified": False,
            "message": "No face detected. Please try again.",
            "confidence": 0.0,
            "timestamp": time.time()
        }

def detect_vote_anomaly(votes_history):
    """
    Simple anomaly detection for voting patterns
    """
    anomalies = []
    
    # Check for rapid voting
    if len(votes_history) > 5:
        time_window = votes_history[-1][2] - votes_history[-5][2] if len(votes_history) >= 5 else 0
        if time_window < 60:  # Less than 1 minute for 5 votes
            anomalies.append({
                "type": "rapid_voting",
                "message": "Suspicious: High voting frequency detected",
                "severity": "high"
            })
    
    # Check for duplicate wallets
    recent_wallets = [vote[1] for vote in votes_history[-10:]]
    if len(set(recent_wallets)) < len(recent_wallets):
        anomalies.append({
            "type": "duplicate_wallet",
            "message": "Suspicious: Duplicate voting pattern detected",
            "severity": "medium"
        })
    
    return {
        "anomaly_detected": len(anomalies) > 0,
        "anomalies": anomalies,
        "total_votes": len(votes_history)
    }

def generate_vote_hash(wallet, candidate_id, election_id):
    """
    Generate a unique hash for each vote
    """
    data = f"{wallet}{candidate_id}{election_id}{time.time()}"
    return hashlib.sha256(data.encode()).hexdigest()[:16].upper()

if __name__ == "__main__":
    # Test the functions
    print("Testing face verification...")
    result = verify_face()
    print(f"Result: {result}")
    
    print("\nTesting anomaly detection...")
    test_votes = [
        ("0x123", 1, 1, time.time()),
        ("0x456", 2, 1, time.time() + 10),
        ("0x789", 1, 1, time.time() + 20),
    ]
    anomaly_result = detect_vote_anomaly(test_votes)
    print(f"Anomaly result: {anomaly_result}")
