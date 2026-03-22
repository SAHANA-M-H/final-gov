import time
from datetime import datetime, timedelta
from collections import defaultdict

class FraudDetection:
    def __init__(self):
        self.votes_history = []
        self.ip_votes = defaultdict(list)
        self.suspicious_patterns = []
        
    def analyze_vote(self, vote_data):
        """Analyze a single vote for fraud patterns"""
        current_time = datetime.now()
        voter_card = vote_data.get('voter_card')
        ip_address = vote_data.get('ip_address', 'unknown')
        
        # Record vote
        vote_record = {
            'voter_card': voter_card,
            'timestamp': current_time,
            'ip_address': ip_address,
            'candidate_id': vote_data.get('candidate_id')
        }
        
        self.votes_history.append(vote_record)
        self.ip_votes[ip_address].append(current_time)
        
        # Check for suspicious patterns
        alerts = []
        
        # 1. Rapid voting from same IP
        recent_votes = [t for t in self.ip_votes[ip_address] 
                      if current_time - t <= timedelta(minutes=5)]
        
        if len(recent_votes) > 3:
            alerts.append({
                'type': 'rapid_voting',
                'severity': 'high',
                'message': f'More than 3 votes from IP {ip_address} in 5 minutes',
                'ip': ip_address,
                'vote_count': len(recent_votes)
            })
        
        # 2. Multiple votes from same voter card
        voter_votes = [v for v in self.votes_history if v['voter_card'] == voter_card]
        
        if len(voter_votes) > 1:
            alerts.append({
                'type': 'duplicate_voter',
                'severity': 'critical',
                'message': f'Multiple votes detected for voter card {voter_card}',
                'voter_card': voter_card,
                'vote_count': len(voter_votes)
            })
        
        # 3. Suspicious timing patterns
        if len(self.votes_history) > 10:
            vote_times = [v['timestamp'] for v in self.votes_history[-20:]]
            time_gaps = []
            
            for i in range(1, len(vote_times)):
                gap = (vote_times[i] - vote_times[i-1]).total_seconds()
                time_gaps.append(gap)
            
            # Check if votes are too regular (bot-like)
            if time_gaps and max(time_gaps) - min(time_gaps) < 5:
                alerts.append({
                    'type': 'bot_pattern',
                    'severity': 'medium',
                    'message': 'Suspicious regular voting pattern detected',
                    'pattern': 'regular_intervals'
                })
        
        # 4. High volume in short time
        recent_total = len([v for v in self.votes_history 
                          if current_time - v['timestamp'] <= timedelta(minutes=10)])
        
        if recent_total > 20:
            alerts.append({
                'type': 'high_volume',
                'severity': 'high',
                'message': f'Unusually high voting volume: {recent_total} votes in 10 minutes',
                'volume': recent_total
            })
        
        return {
            'is_suspicious': len(alerts) > 0,
            'alerts': alerts,
            'confidence': self.calculate_confidence(alerts),
            'vote_id': len(self.votes_history)
        }
    
    def calculate_confidence(self, alerts):
        """Calculate confidence score for fraud detection"""
        if not alerts:
            return 0.0
        
        severity_weights = {'low': 1, 'medium': 2, 'high': 3, 'critical': 4}
        total_weight = sum(severity_weights.get(alert['severity'], 1) for alert in alerts)
        
        # Normalize to 0-100 scale
        confidence = min(100, (total_weight / 10) * 100)
        return round(confidence, 1)
    
    def get_statistics(self):
        """Get voting statistics for dashboard"""
        if not self.votes_history:
            return {}
        
        total_votes = len(self.votes_history)
        unique_voters = len(set(v['voter_card'] for v in self.votes_history))
        unique_ips = len(set(v['ip_address'] for v in self.votes_history))
        
        return {
            'total_votes': total_votes,
            'unique_voters': unique_voters,
            'unique_ips': unique_ips,
            'suspicious_patterns': len(self.suspicious_patterns),
            'recent_alerts': self.get_recent_alerts()
        }
    
    def get_recent_alerts(self):
        """Get alerts from the last hour"""
        one_hour_ago = datetime.now() - timedelta(hours=1)
        return [alert for alert in self.suspicious_patterns 
                if alert.get('timestamp', datetime.now()) > one_hour_ago]

# Global fraud detection instance
fraud_detector = FraudDetection()

def analyze_voting_pattern(vote_data):
    """Main function to analyze voting patterns"""
    return fraud_detector.analyze_vote(vote_data)

def get_fraud_statistics():
    """Get fraud detection statistics"""
    return fraud_detector.get_statistics()
