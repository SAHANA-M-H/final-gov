from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import sqlite3
import hashlib
import threading
import os
import json
from datetime import datetime
import time
import ai_fraud_detection
from ai_fraud_detection import analyze_voting_pattern, get_fraud_statistics
from qr_receipt import generate_vote_receipt
from pymongo import MongoClient
from bson.objectid import ObjectId

# MongoDB Connection
client = MongoClient("mongodb://localhost:27017/")
db = client["voting_system"]

# Collections
voters_collection = db["voters"]
candidates_collection = db["candidates"]
votes_collection = db["votes"]
elections_collection = db["elections"]

# ----------------------------------
# FLASK APP
# ----------------------------------

app = Flask(__name__, static_folder="../frontend", static_url_path="")
CORS(app)

DATABASE = "voting_system.db"

# ----------------------------------
# BLOCKCHAIN IMPLEMENTATION
# ----------------------------------

class Blockchain:
    def __init__(self):
        self.chain = []
        self.create_genesis_block()

    def create_genesis_block(self):
        block = {
            "index": 0,
            "timestamp": datetime.now().isoformat(),
            "vote": {"message": "Genesis Block"},
            "previous_hash": "0",
        }
        block["hash"] = self.calculate_hash(block)
        self.chain.append(block)

    def calculate_hash(self, block):
        """Calculate hash for a block with consistent serialization"""
        try:
            # Convert vote data to string consistently
            vote_data = block["vote"]
            if isinstance(vote_data, dict):
                # Sort keys for consistent hashing
                vote_string = json.dumps(vote_data, sort_keys=True, default=str)
            else:
                vote_string = str(vote_data)
            
            block_string = f"{block['index']}{block['timestamp']}{vote_string}{block['previous_hash']}"
            return hashlib.sha256(block_string.encode()).hexdigest()
        except Exception as e:
            print(f"DEBUG - Hash calculation error: {str(e)}")
            # Fallback to simple string conversion
            block_string = f"{block['index']}{block['timestamp']}{str(block['vote'])}{block['previous_hash']}"
            return hashlib.sha256(block_string.encode()).hexdigest()

    def create_block(self, vote_data):
        previous_block = self.chain[-1]
        block = {
            "index": len(self.chain),
            "timestamp": datetime.now().isoformat(),
            "vote": vote_data,
            "previous_hash": previous_block["hash"]
        }
        block["hash"] = self.calculate_hash(block)
        self.chain.append(block)
        return block

    def get_chain(self):
        return self.chain

    def is_valid(self):
        """Validate the entire blockchain"""
        try:
            for i in range(1, len(self.chain)):
                current = self.chain[i]
                previous = self.chain[i - 1]
                
                # Check if previous hash matches
                if current["previous_hash"] != previous["hash"]:
                    print(f"DEBUG - Block {i} previous hash mismatch")
                    print(f"Expected: {previous['hash']}")
                    print(f"Got: {current['previous_hash']}")
                    return False
                
                # Check if current hash is valid
                calculated_hash = self.calculate_hash(current)
                if current["hash"] != calculated_hash:
                    print(f"DEBUG - Block {i} hash mismatch")
                    print(f"Expected: {calculated_hash}")
                    print(f"Got: {current['hash']}")
                    return False
                    
            return True
        except Exception as e:
            print(f"DEBUG - Blockchain validation error: {str(e)}")
            return False
    
    def reset_blockchain(self):
        """Reset blockchain to only genesis block"""
        self.chain = []
        self.create_genesis_block()
        print("DEBUG - Blockchain reset to genesis block")

blockchain = Blockchain()

# ----------------------------------
# NETWORK NODES (SIMULATION)
# ----------------------------------

nodes = [
    "http://localhost:5000",
    "http://localhost:5001",
    "http://localhost:5002"
]

def broadcast_vote(vote_data):
    def simulate(node):
        print(f"Broadcasting vote to {node}")
    
    threads = []
    for node in nodes:
        t = threading.Thread(target=simulate, args=(node,))
        threads.append(t)
        t.start()
    
    for t in threads:
        t.join()

# ----------------------------------
# DATABASE INITIALIZATION
# ----------------------------------

def init_mongodb():
    """Initialize MongoDB with sample data"""
    
    # Create sample election if none exists
    if elections_collection.count_documents({}) == 0:
        election = {
            "title": "2024 Presidential Election",
            "description": "Secure national election using blockchain-based voting system.",
            "start_time": datetime.now().strftime('%Y-%m-%d 08:00:00'),
            "end_time": datetime.now().strftime('%Y-%m-%d 18:00:00'),
            "is_active": True,
            "created_at": datetime.now()
        }
        elections_collection.insert_one(election)
        print("Sample election created")
    
    # Get the first election ID for candidates
    election = elections_collection.find_one({})
    election_id = election["_id"] if election else None
    
    # Insert sample candidates if none exist
    if candidates_collection.count_documents({}) == 0 and election_id:
        candidates = [
            {"name": "John Doe", "election_id": election_id, "vote_count": 0, "party": "National Party"},
            {"name": "Alice Smith", "election_id": election_id, "vote_count": 0, "party": "People Party"},
            {"name": "Michael Brown", "election_id": election_id, "vote_count": 0, "party": "Unity Party"}
        ]
        candidates_collection.insert_many(candidates)
        print("Sample candidates inserted")
    
    # Insert sample voters if none exist
    if voters_collection.count_documents({}) == 0:
        voters = [
            {"name": "Rahul Kumar", "voter_card": "VOTER001", "has_voted": False},
            {"name": "Priya Sharma", "voter_card": "VOTER002", "has_voted": False},
            {"name": "Amit Patel", "voter_card": "VOTER003", "has_voted": False},
            {"name": "Sneha Reddy", "voter_card": "VOTER004", "has_voted": False},
            {"name": "Vikram Singh", "voter_card": "VOTER005", "has_voted": False}
        ]
        voters_collection.insert_many(voters)
        print("Sample voters inserted")

# Initialize MongoDB on startup
init_mongodb()

# ----------------------------------
# ROUTES
# ----------------------------------

@app.route("/voter-login.html")
def voter_login_page():
    """Serve voter login page"""
    return send_from_directory("../frontend", "voter-login.html")

@app.route("/admin-login.html")
def admin_login_page():
    """Serve admin login page"""
    return send_from_directory("../frontend", "admin-login.html")

@app.route("/vote.html")
def vote_page():
    """Serve voting page"""
    return send_from_directory("../frontend", "vote.html")

@app.route("/")
def home():
    return send_from_directory("../frontend", "index.html")

@app.route("/api/vote", methods=["POST"])
def vote():
    """Cast a vote using MongoDB"""
    try:
        data = request.json
        name = data.get("name")
        # Handle both voter_card and voterCard for compatibility
        voter_card = data.get("voter_card") or data.get("voterCard")
        candidate_id = data.get("candidate_id")
        
        print(f"DEBUG - Vote attempt: name={name}, voter_card={voter_card}, candidate_id={candidate_id}")
        
        if not all([name, voter_card, candidate_id]):
            return jsonify({"error": "Missing fields"}), 400
        
        # Get candidate and election info from MongoDB
        candidate = candidates_collection.find_one({"_id": ObjectId(candidate_id)})
        
        if not candidate:
            return jsonify({"error": "Invalid candidate"}), 400
        
        # Check if voter already voted
        existing_vote = votes_collection.find_one({"voter_card": voter_card})
        
        if existing_vote:
            return jsonify({"error": "You already voted"}), 409
        
        # Record vote in MongoDB
        vote_data = {
            "name": name,
            "voter_card": voter_card,
            "candidate_id": str(ObjectId(candidate_id)),  # Convert to string for blockchain
            "election_id": str(candidate.get("election_id")) if candidate.get("election_id") else None,
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "ip_address": request.remote_addr
        }
        
        votes_collection.insert_one(vote_data)
        
        # Update candidate vote_count - CRITICAL FIX
        candidates_collection.update_one(
            {"_id": ObjectId(candidate_id)},
            {"$inc": {"vote_count": 1}}
        )
        
        # Update voter has_voted status
        voters_collection.update_one(
            {"voter_card": voter_card},
            {"$set": {"has_voted": True}}
        )
        
        print(f"DEBUG - Vote recorded successfully for candidate {candidate_id}")
        
        # Create blockchain block - CRITICAL FOR BLOCKCHAIN UPDATES
        block = blockchain.create_block(vote_data)
        broadcast_vote(vote_data)
        
        print(f"DEBUG - Blockchain block created: #{block['index']}")
        print(f"DEBUG - Block hash: {block['hash']}")
        
        return jsonify({
            "message": "Vote recorded successfully",
            "block_index": block["index"],
            "block_hash": block["hash"],
            "time": vote_data["time"]
        })
        
    except Exception as e:
        print(f"DEBUG - Vote error: {str(e)}")
        return jsonify({"error": str(e)}), 500

@app.route("/api/ledger")
def ledger():
    return jsonify({
        "chain": blockchain.get_chain(),
        "valid": blockchain.is_valid(),
        "length": len(blockchain.chain)
    })

@app.route("/api/nodes")
def get_nodes():
    return jsonify({
        "nodes": nodes,
        "count": len(nodes)
    })

@app.route("/api/fraud-stats")
def fraud_stats():
    """Get AI fraud detection statistics"""
    return jsonify(get_fraud_statistics())

@app.route("/api/security-alerts")
def security_alerts():
    """Get recent security alerts"""
    stats = get_fraud_statistics()
    return jsonify({
        "alerts": stats.get('recent_alerts', []),
        "threat_level": calculate_threat_level(stats),
        "recommendations": get_security_recommendations(stats)
    })

def calculate_threat_level(stats):
    """Calculate overall threat level"""
    suspicious_count = len(stats.get('recent_alerts', []))
    
    if suspicious_count == 0:
        return "LOW"
    elif suspicious_count <= 3:
        return "MEDIUM"
    elif suspicious_count <= 7:
        return "HIGH"
    else:
        return "CRITICAL"

def get_security_recommendations(stats):
    """Get security recommendations based on current threats"""
    recommendations = []
    
    suspicious_count = len(stats.get('recent_alerts', []))
    
    if suspicious_count > 0:
        recommendations.append("Monitor voting patterns closely")
        recommendations.append("Consider implementing additional verification")
    
    if suspicious_count > 5:
        recommendations.append("Review recent vote logs")
        recommendations.append("Enable manual verification for suspicious patterns")
    
    return recommendations

@app.route("/api/generate-receipt", methods=["POST"])
def generate_receipt():
    """Generate QR code receipt for a vote"""
    data = request.json
    
    # Create mock block data for receipt
    block_data = {
        "index": len(blockchain.chain),
        "hash": hashlib.sha256(f"receipt_{datetime.now()}".encode()).hexdigest()[:16]
    }
    
    receipt = generate_vote_receipt(data, block_data)
    
    return jsonify({
        "message": "Receipt generated successfully",
        "receipt_id": receipt["receipt_id"],
        "filename": receipt["filename"],
        "receipt_data": receipt["receipt_data"]
    })

@app.route("/api/verify-receipt/<receipt_id>")
def verify_receipt(receipt_id):
    """Verify a vote receipt"""
    verification = verify_vote_receipt(receipt_id)
    return jsonify(verification)

@app.route("/receipts/<filename>")
def serve_receipt(filename):
    """Serve QR code receipt image"""
    from flask import send_from_directory
    
    receipt_dir = "receipts"
    return send_from_directory(receipt_dir, filename)

@app.route("/api/voters")
def get_voters():
    """Get all voters from MongoDB"""
    try:
        voters = list(voters_collection.find({}, {"_id": 0}))  # Exclude _id from results
        return jsonify(voters)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/voters/register", methods=["POST"])
def register_voter():
    """Register a new voter in MongoDB"""
    try:
        data = request.get_json()
        name = data.get("name")
        voter_card = data.get("voter_card")
        
        if not name or not voter_card:
            return jsonify({"error": "Name and voter card are required"}), 400
        
        # Check if voter already exists
        existing_voter = voters_collection.find_one({"voter_card": voter_card})
        
        if existing_voter:
            return jsonify({"error": "Voter with this card number already exists"}), 409
        
        # Create new voter document
        voter = {
            "name": name,
            "voter_card": voter_card,
            "has_voted": False,
            "created_at": datetime.now()
        }
        
        result = voters_collection.insert_one(voter)
        
        return jsonify({
            "success": True,
            "voter_id": str(result.inserted_id),
            "message": "Voter registered successfully"
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/voter/login", methods=["POST"])
def voter_login():
    """Voter authentication endpoint"""
    try:
        data = request.get_json()
        # Handle both voterCard (frontend) and voter_card (standard)
        voter_card = data.get("voterCard") or data.get("voter_card")
        name = data.get("name")
        
        print(f"DEBUG - Login attempt: voter_card={voter_card}, name={name}")
        
        if not voter_card or not name:
            return jsonify({
                "status": "error",
                "message": "Voter card number and name are required"
            }), 400
        
        # Check if voter exists in MongoDB
        voter = voters_collection.find_one({
            "voter_card": voter_card.strip(),
            "name": name.strip()
        })
        
        print(f"DEBUG - Found voter: {voter}")
        
        if voter:
            # Generate a simple session token
            session_token = f"voter-token-{int(time.time())}"
            return jsonify({
                "status": "success",
                "name": voter["name"],
                "voter_card": voter["voter_card"],
                "token": session_token,
                "message": "Authentication successful"
            })
        else:
            # Try to find voter by card only (for debugging)
            voter_by_card = voters_collection.find_one({"voter_card": voter_card.strip()})
            print(f"DEBUG - Voter by card only: {voter_by_card}")
            
            # Try to find voter by name only (for debugging)
            voter_by_name = voters_collection.find_one({"name": name.strip()})
            print(f"DEBUG - Voter by name only: {voter_by_name}")
            
            return jsonify({
                "status": "error",
                "message": "Voter not found"
            }), 401
            
    except Exception as e:
        print(f"DEBUG - Login error: {str(e)}")
        return jsonify({
            "status": "error", 
            "message": str(e)
        }), 500

@app.route("/api/elections", methods=["GET"])
def get_elections():
    """Get all elections from MongoDB"""
    try:
        elections = list(elections_collection.find({}))
        # Convert ObjectId to string for JSON serialization
        for election in elections:
            election["_id"] = str(election["_id"])
        return jsonify(elections)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/elections", methods=["POST"])
def create_election():
    """Create a new election in MongoDB"""
    try:
        data = request.get_json()
        title = data.get("title")
        description = data.get("description", "")
        start_time = data.get("start_time")
        end_time = data.get("end_time")
        
        if not title or not start_time or not end_time:
            return jsonify({"error": "Title, start_time, and end_time are required"}), 400
        
        # Create new election document
        election = {
            "title": title,
            "description": description,
            "start_time": start_time,
            "end_time": end_time,
            "is_active": False,
            "created_at": datetime.now()
        }
        
        result = elections_collection.insert_one(election)
        
        return jsonify({
            "success": True,
            "election_id": str(result.inserted_id),
            "message": "Election created successfully"
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/elections/<string:election_id>/activate", methods=["POST"])
def activate_election(election_id):
    """Activate an election in MongoDB"""
    try:
        # Deactivate all elections first
        elections_collection.update_many({}, {"$set": {"is_active": False}})
        
        # Activate the selected election
        result = elections_collection.update_one(
            {"_id": ObjectId(election_id)},
            {"$set": {"is_active": True}}
        )
        
        if result.modified_count > 0:
            return jsonify({
                "success": True,
                "message": "Election activated successfully"
            })
        else:
            return jsonify({"error": "Election not found"}), 404
            
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/candidates", methods=["GET"])
def get_candidates():
    """Get candidates for active election from MongoDB"""
    try:
        # Find active election
        active_election = elections_collection.find_one({"is_active": True})
        
        if active_election:
            # Get candidates for active election
            candidates = list(candidates_collection.find({"election_id": active_election["_id"]}))
        else:
            # If no active election, get all candidates
            candidates = list(candidates_collection.find({}))
        
        # Convert ObjectId to string for JSON serialization
        for candidate in candidates:
            candidate["_id"] = str(candidate["_id"])
            if "election_id" in candidate and candidate["election_id"]:
                candidate["election_id"] = str(candidate["election_id"])
        
        return jsonify(candidates)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/candidates", methods=["POST"])
def add_candidate():
    """Add a candidate to an election in MongoDB"""
    try:
        data = request.get_json()
        name = data.get("name")
        election_id = data.get("election_id")
        
        if not name or not election_id:
            return jsonify({"error": "Name and election_id are required"}), 400
        
        # Create new candidate document
        candidate = {
            "name": name,
            "election_id": ObjectId(election_id),
            "created_at": datetime.now()
        }
        
        result = candidates_collection.insert_one(candidate)
        
        return jsonify({
            "success": True,
            "candidate_id": str(result.inserted_id),
            "message": "Candidate added successfully"
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/candidates/<string:candidate_id>", methods=["DELETE"])
def delete_candidate(candidate_id):
    """Delete a candidate from MongoDB"""
    try:
        result = candidates_collection.delete_one({"_id": ObjectId(candidate_id)})
        
        if result.deleted_count > 0:
            return jsonify({
                "success": True,
                "message": "Candidate deleted successfully"
            })
        else:
            return jsonify({"error": "Candidate not found"}), 404
            
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/results")
def results():
    """Get election results from MongoDB using vote_count field"""
    try:
        # Find active election
        active_election = elections_collection.find_one({"is_active": True})
        
        if active_election:
            # Get candidates for active election with vote counts
            candidates = list(candidates_collection.find({"election_id": active_election["_id"]}))
        else:
            # If no active election, get all candidates
            candidates = list(candidates_collection.find({}))
        
        results = []
        for candidate in candidates:
            # Use the vote_count field directly - CRITICAL FIX
            vote_count = candidate.get("vote_count", 0)
            results.append({
                "name": candidate["name"],
                "votes": vote_count,
                "party": candidate.get("party", "Independent")
            })
        
        print(f"DEBUG - Results: {results}")
        return jsonify(results)
    except Exception as e:
        print(f"DEBUG - Results error: {str(e)}")
        return jsonify({"error": str(e)}), 500

@app.route("/api/admin/stats")
def admin_stats():
    """Get admin dashboard statistics from MongoDB"""
    try:
        # Get total voters from MongoDB
        total_voters = voters_collection.count_documents({})
        
        # Get total votes cast from MongoDB
        total_votes = votes_collection.count_documents({})
        
        # Get active elections from MongoDB
        active_elections = elections_collection.count_documents({"is_active": True})
        
        # Get fraud alerts (from fraud detection system)
        fraud_alerts = get_fraud_statistics()
        
        # Get blockchain info
        blockchain_info = {
            "blocks": len(blockchain.chain),
            "valid": blockchain.is_valid()
        }
        
        # Debug: Print actual counts
        print(f"DEBUG - Total Voters: {total_voters}")
        print(f"DEBUG - Total Votes: {total_votes}")
        print(f"DEBUG - Active Elections: {active_elections}")
        
        return jsonify({
            "total_voters": total_voters,
            "votes_cast": total_votes,
            "active_elections": active_elections,
            "fraud_alerts": fraud_alerts.get("total_alerts", 0),
            "blockchain_blocks": blockchain_info["blocks"],
            "blockchain_valid": blockchain_info["valid"]
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/admin/login", methods=["POST"])
def admin_login():
    """Admin authentication endpoint"""
    try:
        data = request.get_json()
        username = data.get("username")
        password = data.get("password")
        
        # Simple demo authentication (in production, use proper password hashing)
        if username == "admin" and password == "admin123":
            # Generate a simple session token
            session_token = f"admin-token-{int(time.time())}"
            return jsonify({
                "success": True,
                "message": "Authentication successful",
                "token": session_token
            })
        else:
            return jsonify({
                "success": False,
                "error": "Invalid credentials"
            }), 401
            
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/admin")
def admin_panel():
    """Serve admin control panel"""
    return send_from_directory("../frontend", "admin-dashboard.html")

@app.route("/blockchain")
def blockchain_page():
    return send_from_directory("../frontend", "blockchain.html")

@app.route("/api/debug/blockchain")
def debug_blockchain():
    """Debug endpoint to check blockchain status"""
    try:
        chain = blockchain.get_chain()
        is_valid = blockchain.is_valid()
        
        debug_info = {
            "chain_length": len(chain),
            "is_valid": is_valid,
            "genesis_block": chain[0] if chain else None,
            "latest_block": chain[-1] if chain else None,
            "full_chain": chain
        }
        
        print(f"DEBUG - Blockchain status: {debug_info}")
        return jsonify(debug_info)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/debug/reset-blockchain", methods=["POST"])
def reset_blockchain():
    """Reset blockchain to genesis block"""
    try:
        blockchain.reset_blockchain()
        return jsonify({
            "message": "Blockchain reset successfully",
            "chain_length": len(blockchain.get_chain())
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/debug/database")
def debug_database():
    """Debug endpoint to check database contents"""
    try:
        voters = list(voters_collection.find({}, {"_id": 0}))
        candidates = list(candidates_collection.find({}, {"_id": 0}))
        votes = list(votes_collection.find({}, {"_id": 0}))
        elections = list(elections_collection.find({}, {"_id": 0}))
        
        return jsonify({
            "voters_count": len(voters),
            "candidates_count": len(candidates),
            "votes_count": len(votes),
            "elections_count": len(elections),
            "voters": voters,
            "candidates": candidates,
            "votes": votes,
            "elections": elections
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/test")
def test():
    return "Voting API is working!"

# ----------------------------------
# MAIN
# ----------------------------------

if __name__ == "__main__":
    print("🚀 Blockchain Voting Server Started")
    print("Open → http://localhost:5000")
    app.run(host="127.0.0.1", port=5000, debug=True)
