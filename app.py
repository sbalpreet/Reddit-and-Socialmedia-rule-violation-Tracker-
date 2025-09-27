from flask import Flask, request, jsonify
from flask_cors import CORS
from main import ViolationDetector
from reddit_client import RedditClient
from rule_embedder import RuleEmbedder
from config import *
import json
import os
from datetime import datetime

app = Flask(__name__)
CORS(app)  # Enable CORS for frontend communication

# Initialize the violation detector
detector = None

def get_detector():
    """Get or create the violation detector instance"""
    global detector
    if detector is None:
        detector = ViolationDetector()
    return detector

@app.route('/')
def home():
    """Health check endpoint"""
    return jsonify({
        'status': 'success',
        'message': 'Reddit AI Moderation API is running',
        'timestamp': datetime.now().isoformat()
    })

@app.route('/api/health', methods=['GET'])
def health_check():
    """Detailed health check with system status"""
    try:
        detector = get_detector()
        return jsonify({
            'status': 'success',
            'api_version': '1.0.0',
            'timestamp': datetime.now().isoformat(),
            'services': {
                'violation_detector': 'active',
                'reddit_client': 'active' if detector.reddit_client else 'inactive',
                'llm_provider': 'active' if detector.llm else 'inactive'
            },
            'configuration': {
                'similarity_threshold': SIMILARITY_THRESHOLD,
                'embedding_model': EMBEDDING_MODEL,
                'llm_model': llm_model
            }
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Health check failed: {str(e)}',
            'timestamp': datetime.now().isoformat()
        }), 500

@app.route('/api/analyze/comment', methods=['POST'])
def analyze_single_comment():
    """Analyze a single comment for violations"""
    try:
        data = request.get_json()
        
        if not data or 'comment_text' not in data:
            return jsonify({
                'status': 'error',
                'message': 'comment_text is required'
            }), 400
        
        comment_text = data['comment_text']
        custom_rules = data.get('custom_rules', None)
        
        detector = get_detector()
        result = detector.analyze_single_comment(comment_text, custom_rules)
        
        return jsonify(json.loads(result))
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Analysis failed: {str(e)}',
            'timestamp': datetime.now().isoformat()
        }), 500

@app.route('/api/analyze/batch', methods=['POST'])
def analyze_multiple_comments():
    """Analyze multiple comments for violations"""
    try:
        data = request.get_json()
        
        if not data or 'comments' not in data:
            return jsonify({
                'status': 'error',
                'message': 'comments array is required'
            }), 400
        
        comments = data['comments']
        custom_rules = data.get('custom_rules', None)
        
        detector = get_detector()
        result = detector.process_multiple_comments(comments)
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Batch analysis failed: {str(e)}',
            'timestamp': datetime.now().isoformat()
        }), 500

@app.route('/api/reddit/analyze', methods=['POST'])
def analyze_subreddit():
    """Analyze comments from a subreddit"""
    try:
        data = request.get_json()
        
        if not data or 'subreddit' not in data:
            return jsonify({
                'status': 'error',
                'message': 'subreddit is required'
            }), 400
        
        subreddit_name = data['subreddit']
        limit = data.get('limit', 50)
        custom_rules = data.get('custom_rules', None)
        
        detector = get_detector()
        result = detector.batch_analyze_subreddit(subreddit_name, limit, custom_rules)
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Subreddit analysis failed: {str(e)}',
            'timestamp': datetime.now().isoformat()
        }), 500

@app.route('/api/reddit/comments', methods=['GET'])
def get_reddit_comments():
    """Get live comments from a subreddit"""
    try:
        subreddit = request.args.get('subreddit')
        limit = int(request.args.get('limit', 10))
        
        if not subreddit:
            return jsonify({
                'status': 'error',
                'message': 'subreddit parameter is required'
            }), 400
        
        reddit_client = RedditClient()
        comments = reddit_client.get_live_comments(subreddit, limit)
        
        return jsonify({
            'status': 'success',
            'subreddit': subreddit,
            'comments_count': len(comments),
            'comments': comments,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Failed to fetch comments: {str(e)}',
            'timestamp': datetime.now().isoformat()
        }), 500

@app.route('/api/rules/custom', methods=['POST'])
def add_custom_rules():
    """Add custom rules for the current session"""
    try:
        data = request.get_json()
        
        if not data or 'rules' not in data:
            return jsonify({
                'status': 'error',
                'message': 'rules array is required'
            }), 400
        
        custom_rules = data['rules']
        
        detector = get_detector()
        detector.set_custom_rules(custom_rules)
        
        return jsonify({
            'status': 'success',
            'message': f'Added {len(custom_rules)} custom rules',
            'rules_count': len(custom_rules),
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Failed to add custom rules: {str(e)}',
            'timestamp': datetime.now().isoformat()
        }), 500

"""@app.route('/api/rules/search', methods=['POST'])
def search_rules():
    """"""Search for similar rules""""""
    try:
        data = request.get_json()
        
        if not data or 'query' not in data:
            return jsonify({
                'status': 'error',
                'message': 'query is required'
            }), 400
        
        query = data['query']
        n_results = data.get('n_results', 3)
        
        detector = get_detector()
        results = detector.rule_embedder.search_similar_rules(query, n_results)
        
        # Format results for frontend
        formatted_results = {
            'global_rules': [],
            'custom_rules': []
        }
        
        for rule_doc, score in results['global']:
            formatted_results['global_rules'].append({
                'rule_text': rule_doc.page_content,
                'similarity_score': round(1 - score, 3),
                'metadata': rule_doc.metadata
            })
        
        for rule_doc, score in results['custom']:
            formatted_results['custom_rules'].append({
                'rule_text': rule_doc.page_content,
                'similarity_score': round(1 - score, 3),
                'metadata': rule_doc.metadata
            })
        
        return jsonify({
            'status': 'success',
            'query': query,
            'results': formatted_results,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Rule search failed: {str(e)}',
            'timestamp': datetime.now().isoformat()
        }), 500"""

@app.route('/api/reddit/monitor/start', methods=['POST'])
def start_monitoring():
    """Start real-time monitoring of a subreddit"""
    try:
        data = request.get_json()
        
        if not data or 'subreddit' not in data:
            return jsonify({
                'status': 'error',
                'message': 'subreddit is required'
            }), 400
        
        subreddit_name = data['subreddit']
        custom_rules = data.get('custom_rules', None)
        
        detector = get_detector()
        
        # Start monitoring in a separate thread (for production, use proper task queue)
        import threading
        monitor_thread = threading.Thread(
            target=detector.start_real_time_monitoring,
            args=(subreddit_name, custom_rules)
        )
        monitor_thread.daemon = True
        monitor_thread.start()
        
        return jsonify({
            'status': 'success',
            'message': f'Started monitoring r/{subreddit_name}',
            'subreddit': subreddit_name,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Failed to start monitoring: {str(e)}',
            'timestamp': datetime.now().isoformat()
        }), 500

@app.route('/api/config', methods=['GET'])
def get_configuration():
    """Get current configuration settings"""
    try:
        return jsonify({
            'status': 'success',
            'configuration': {
                'similarity_threshold': SIMILARITY_THRESHOLD,
                'embedding_model': EMBEDDING_MODEL,
                'llm_model': llm_model,
                'chroma_path': CHROMA_PATH,
                'global_rules_file': GLOBAL_RULES_FILE
            },
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Failed to get configuration: {str(e)}',
            'timestamp': datetime.now().isoformat()
        }), 500

@app.errorhandler(404)
def not_found(error):
    return jsonify({
        'status': 'error',
        'message': 'Endpoint not found',
        'timestamp': datetime.now().isoformat()
    }), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({
        'status': 'error',
        'message': 'Internal server error',
        'timestamp': datetime.now().isoformat()
    }), 500

if __name__ == '__main__':
    # Initialize the detector on startup
    print("🚀 Starting Reddit AI Moderation API...")
    print("📋 Loading global rules...")
    
    try:
        detector = get_detector()
        print("✅ API ready for requests")
    except Exception as e:
        print(f"❌ Failed to initialize: {e}")
    
    # Run the Flask app
    app.run(debug=True, host='0.0.0.0', port=5000)
