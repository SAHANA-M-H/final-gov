from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import sqlite3
from datetime import datetime
import hashlib
import json
import time

app = Flask(__name__, static_folder="frontend", static_url_path="")
CORS(app)

DATABASE = "voting_system.db"

# Blockchain implementation
class Blockchain:
    def __init__(self):
        self.chain = []
        self.create_genesis_block()
    
    def create_genesis_block(self):
        """Create the first block of the chain"""
        genesis_block = {
            'index': 0,
            'timestamp': datetime.now().isoformat(),
            'vote': {'message': 'Genesis Block - Voting System Started'},
            'previous_hash': '0',
            'hash': self.calculate_hash(0, {'message': 'Genesis Block - Voting System Started'}, '0')
        }
        self.chain.append(genesis_block)
    
    def calculate_hash(self, index, vote_data, previous_hash):
        """Calculate SHA-256 hash of a block"""
        block_string = f"{index}{vote_data}{previous_hash}"
        return hashlib.sha256(block_string.encode()).hexdigest()
    
    def create_block(self, vote_data):
        """Create a new block"""
        previous_block = self.chain[-1] if self.chain else None
        index = len(self.chain)
        previous_hash = previous_block['hash'] if previous_block else '0'
        
        block = {
            'index': index,
            'timestamp': datetime.now().isoformat(),
            'vote': vote_data,
            'previous_hash': previous_hash,
            'hash': self.calculate_hash(index, vote_data, previous_hash)
        }
        
        self.chain.append(block)
        return block
    
    def get_chain(self):
        """Return the full blockchain"""
        return self.chain
    
    def is_valid(self):
        """Validate the blockchain"""
        for i in range(1, len(self.chain)):
            current_block = self.chain[i]
            previous_block = self.chain[i - 1]
            
            if current_block['previous_hash'] != previous_block['hash']:
                return False
            
            # Recalculate hash to verify
            calculated_hash = self.calculate_hash(
                current_block['index'],
                current_block['vote'],
                current_block['previous_hash']
            )
            
            if current_block['hash'] != calculated_hash:
                return False
        
        return True

# Global blockchain instance
blockchain = Blockchain()

# Network nodes for decentralization
nodes = [
    "http://localhost:5000",
    "http://localhost:5001",  # Simulated node 2
    "http://localhost:5002"   # Simulated node 3
]

def broadcast_vote(vote_data):
    """Broadcast vote to all nodes"""
    import threading
    
    def broadcast_to_node(node):
        print(f"Broadcasting vote to {node}: {vote_data}")
        # In real implementation, this would be HTTP requests
        # For demo, we'll just simulate the broadcast
    
    # Broadcast to all nodes in parallel
    threads = []
    for node in nodes:
        thread = threading.Thread(target=broadcast_to_node, args=(node,))
        threads.append(thread)
        thread.start()
    
    # Wait for all broadcasts to complete
    for thread in threads:
        thread.join()

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    
    # Create voters table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS voters (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            voter_card TEXT UNIQUE
        )
    ''')
    
    # Create candidates table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS candidates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT
        )
    ''')
    
    # Create votes table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS votes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            voter_card TEXT,
            candidate_id INTEGER,
            vote_time DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Insert sample candidates if empty
    cursor = conn.execute("SELECT COUNT(*) as count FROM candidates")
    candidate_count = cursor.fetchone()['count']
    
    if candidate_count == 0:
        candidates = [
            ('John Doe',),
            ('Alice Smith',),
            ('Michael Brown',)
        ]
        
        for name in candidates:
            conn.execute("INSERT INTO candidates(name) VALUES (?)", (name,))
        
        print("Sample candidates inserted")
    
    conn.commit()
    conn.close()
    print("Database initialized successfully")

@app.route("/")
def home():
    return send_from_directory("frontend", "index.html")

@app.route("/api/candidates")
def get_candidates():
    conn = get_db()
    rows = conn.execute("SELECT * FROM candidates").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route("/api/vote", methods=["POST"])
def vote():
    data = request.json
    name = data.get("name")
    voter_card = data.get("voter_card")
    candidate_id = data.get("candidate_id")
    
    if not all([name, voter_card, candidate_id]):
        return jsonify({"error": "Missing required fields"}), 400
    
    conn = get_db()
    
    # Check if person already voted
    existing = conn.execute(
        "SELECT * FROM votes WHERE voter_card=?",
        (voter_card,)
    ).fetchone()
    
    if existing:
        conn.close()
        return jsonify({"error": "You already voted"}), 409
    
    # Register voter
    conn.execute(
        "INSERT OR IGNORE INTO voters(name, voter_card) VALUES (?, ?)",
        (name, voter_card)
    )
    
    # Record vote in database
    conn.execute(
        "INSERT INTO votes(voter_card, candidate_id) VALUES (?, ?)",
        (voter_card, candidate_id)
    )
    
    conn.commit()
    
    # Create vote data for blockchain
    vote_data = {
        "name": name,
        "voter_card": voter_card,
        "candidate_id": candidate_id,
        "vote_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    
    # Add to blockchain
    block = blockchain.create_block(vote_data)
    
    # Broadcast to network (decentralization)
    broadcast_vote(vote_data)
    
    vote_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    conn.close()
    
    return {
        "message": "Vote recorded on blockchain",
        "name": name,
        "voter_card": voter_card,
        "time": vote_time,
        "block": {
            "index": block['index'],
            "hash": block['hash'],
            "timestamp": block['timestamp']
        },
        "broadcast": True
    }

@app.route("/api/results")
def results():
    conn = get_db()
    
    rows = conn.execute("""
        SELECT c.name, COUNT(v.id) as votes
        FROM candidates c
        LEFT JOIN votes v
        ON c.id = v.candidate_id
        GROUP BY c.id
    """).fetchall()
    
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route("/api/ledger")
def ledger():
    """Return the complete blockchain ledger for transparency"""
    return jsonify({
        "blockchain": blockchain.get_chain(),
        "length": len(blockchain.chain),
        "valid": blockchain.is_valid()
    })

@app.route("/api/receive_vote", methods=["POST"])
def receive_vote():
    """Receive vote from other nodes (for decentralization)"""
    vote_data = request.json
    print(f"Received vote from network: {vote_data}")
    
    # In a real implementation, this would validate and add to blockchain
    # For demo, we'll just acknowledge receipt
    return jsonify({"message": "Vote received", "status": "success"})

@app.route("/api/nodes")
def get_nodes():
    """Get all nodes in the network"""
    return jsonify({
        "nodes": nodes,
        "length": len(nodes)
    })

@app.route("/api/blockchain-stats")
def blockchain_stats():
    """Get blockchain statistics"""
    chain = blockchain.get_chain()
    
    return jsonify({
        "blocks": len(chain),
        "valid": blockchain.is_valid(),
        "last_block": chain[-1] if chain else None,
        "nodes": len(nodes)
    })

@app.route("/blockchain")
def blockchain_explorer():
    """Serve blockchain explorer page"""
    return send_from_directory("frontend", "blockchain.html")

if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)
