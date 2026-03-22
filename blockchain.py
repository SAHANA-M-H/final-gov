import hashlib
import json
import time
from datetime import datetime

class Blockchain:
    def __init__(self):
        self.chain = []
        self.pending_votes = []
        self.nodes = set()
        self.create_block(previous_hash='1', vote_data={'message': 'Genesis Block'})
    
    def create_block(self, previous_hash, vote_data):
        """Create a new block in the blockchain"""
        block = {
            'index': len(self.chain) + 1,
            'timestamp': datetime.now().isoformat(),
            'vote': vote_data,
            'previous_hash': previous_hash
        }
        
        # Calculate block hash
        block_string = json.dumps(block, sort_keys=True).encode()
        block['hash'] = hashlib.sha256(block_string).hexdigest()
        
        return block
    
    def add_vote(self, vote_data):
        """Add a new vote to the blockchain"""
        previous_hash = self.chain[-1]['hash'] if self.chain else '1'
        
        block = self.create_block(previous_hash, vote_data)
        self.chain.append(block)
        
        # Clear pending votes
        self.pending_votes = []
        
        return block
    
    def add_node(self, address):
        """Add a new node to the network"""
        self.nodes.add(address)
    
    def get_chain(self):
        """Return the full blockchain"""
        return self.chain
    
    def get_last_block(self):
        """Get the last block in the chain"""
        return self.chain[-1] if self.chain else None
    
    def is_chain_valid(self):
        """Validate the blockchain"""
        for i in range(1, len(self.chain)):
            current_block = self.chain[i]
            previous_block = self.chain[i - 1]
            
            # Check if previous_hash matches
            if current_block['previous_hash'] != previous_block['hash']:
                return False
            
            # Recalculate hash to verify integrity
            block_copy = current_block.copy()
            block_copy.pop('hash')
            block_string = json.dumps(block_copy, sort_keys=True).encode()
            calculated_hash = hashlib.sha256(block_string).hexdigest()
            
            if current_block['hash'] != calculated_hash:
                return False
        
        return True
    
    def to_dict(self):
        """Convert blockchain to dictionary for JSON response"""
        return {
            'chain': self.chain,
            'length': len(self.chain),
            'nodes': list(self.nodes)
        }

# Global blockchain instance
blockchain = Blockchain()

def init_blockchain():
    """Initialize blockchain with existing votes from database"""
    import sqlite3
    
    conn = sqlite3.connect('voting_system.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # Get existing votes
    votes = cursor.execute('''
        SELECT v.voter_card, c.name as candidate_name, v.vote_time, v.id
        FROM votes v
        JOIN candidates c ON v.candidate_id = c.id
        ORDER BY v.id
    ''').fetchall()
    
    # Add existing votes to blockchain
    for vote in votes:
        vote_data = {
            'voter_card': vote['voter_card'],
            'candidate_name': vote['candidate_name'],
            'vote_time': vote['vote_time'],
            'vote_id': vote['id']
        }
        blockchain.add_vote(vote_data)
    
    conn.close()
    print(f"Blockchain initialized with {len(blockchain.chain)} blocks")

def broadcast_vote(vote_data, nodes):
    """Broadcast vote to all nodes in the network"""
    import requests
    
    for node in nodes:
        try:
            response = requests.post(
                f"{node}/api/receive_vote",
                json=vote_data,
                timeout=5
            )
            print(f"Broadcasted to {node}: {response.status_code}")
        except Exception as e:
            print(f"Failed to broadcast to {node}: {e}")

def create_vote_block(vote_data):
    """Create a new block and add to blockchain"""
    return blockchain.add_vote(vote_data)
