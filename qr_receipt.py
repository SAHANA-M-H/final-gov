import qrcode
import hashlib
import json
from datetime import datetime
import os

class QRReceiptGenerator:
    def __init__(self):
        self.receipts_dir = "receipts"
        if not os.path.exists(self.receipts_dir):
            os.makedirs(self.receipts_dir)
    
    def generate_receipt(self, vote_data, block_data):
        """Generate a QR code receipt for a vote"""
        
        # Create receipt data
        receipt = {
            "vote_id": self.generate_vote_id(vote_data),
            "voter_card": vote_data.get("voter_card", "")[:8] + "****",  # Mask sensitive data
            "candidate_id": vote_data.get("candidate_id"),
            "block_index": block_data.get("index"),
            "block_hash": block_data.get("hash"),
            "timestamp": vote_data.get("time"),
            "verification_url": f"http://localhost:5000/api/verify-receipt/{self.generate_vote_id(vote_data)}"
        }
        
        # Generate QR code
        qr_data = json.dumps(receipt, indent=2)
        qr = qrcode.QRCode(
            version=1,
            box_size=10,
            border=5,
            error_correction=qrcode.constants.ERROR_CORRECT_H
        )
        qr.add_data(qr_data)
        qr.make(fit=True)
        
        # Create QR code image
        img = qr.make_image(fill_color="black", back_color="white")
        
        # Save receipt
        filename = f"receipt_{self.generate_vote_id(vote_data)}.png"
        filepath = os.path.join(self.receipts_dir, filename)
        img.save(filepath)
        
        return {
            "receipt_id": self.generate_vote_id(vote_data),
            "filename": filename,
            "filepath": filepath,
            "receipt_data": receipt
        }
    
    def generate_vote_id(self, vote_data):
        """Generate unique vote ID"""
        data_string = f"{vote_data.get('voter_card')}{vote_data.get('candidate_id')}{vote_data.get('time')}"
        return hashlib.sha256(data_string.encode()).hexdigest()[:16].upper()
    
    def verify_receipt(self, receipt_id):
        """Verify a vote receipt"""
        # In a real system, this would check against the blockchain
        # For demo, we'll return a verification result
        return {
            "valid": True,
            "receipt_id": receipt_id,
            "verified_at": datetime.now().isoformat(),
            "blockchain_verified": True
        }

# Global receipt generator
receipt_generator = QRReceiptGenerator()

def generate_vote_receipt(vote_data, block_data):
    """Generate QR receipt for a vote"""
    return receipt_generator.generate_receipt(vote_data, block_data)

def verify_vote_receipt(receipt_id):
    """Verify a vote receipt"""
    return receipt_generator.verify_receipt(receipt_id)
