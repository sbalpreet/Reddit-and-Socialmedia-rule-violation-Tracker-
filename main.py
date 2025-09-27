from rule_embedder import RuleEmbedder
from reddit_client import RedditClient
from config import *
from datetime import datetime 
import json

try:
    from langchain_groq import ChatGroq
except ImportError:
    ChatGroq = None
#from langchain_community.llms import Ollama
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain.chains import LLMChain
from dotenv import load_dotenv


class ViolationDetector:
    def __init__(self):
        self.rule_embedder=RuleEmbedder()
        self.reddit_client=RedditClient()

        if GROQ_API_KEY and ChatGroq:
            try:
                self.llm=ChatGroq(
                    groq_api_key= GROQ_API_KEY,
                    model_name=llm_model,
                    temperature=0.1
                )
                self.explanation_chain=self._create_explanation_chain()
            except Exception as e:
                print(f"⚠️  Failed to initialize ChatGroq: {e}")
                self.llm=None
        else:
            self.llm=None 
            print("⚠️  Groq API key not found or ChatGroq not available. LLM explanations disabled.")

        self.rule_embedder.load_global_rules();


    def create_explanation_chain(self):
        "Create a langchain chain for implementing vioation explanation "
        prompt_template=ChatPromptTemplate.from_messages([
            ("system", """You are a content moderation assistant. Explain why a comment violates a specific rule in a clear, concise manner.
            
            Rule: {rule_text}
            Comment: {comment_text}
            Similarity Score: {similarity_score}
            
            Provide a brief explanation (1-2 sentences) that would help moderators understand the violation.
            Focus on the specific language or context that violates the rule."""),
            ("human", "Please explain why this comment violates the rule.")
        ])

        return LLMChain(llm=self.llm,prompt=prompt_template)

    def set_custom_rules(self, custom_rules):
        """Set custom rules for the current session"""
        self.rule_embedder.add_custom_rules(custom_rules)
        print(f"🔧 Custom rules set: {custom_rules}")

    def check_comment_violation(self,comment_text):
        """Check if a single comment violates any rules using LangChain similarity search"""
        search_results=self.rule_embedder.search_similar_rules(comment_text,n_results=5)

        violations=[]

        #process global rules
        for rule_doc, similarity_score in search_results['global']:
            # Convert distance to similarity (LangChain returns distance)
            similarity = 1 - similarity_score
            
            if similarity > SIMILARITY_THRESHOLD:
                violation_data = {
                    'rule_type': 'global',
                    'rule_id': rule_doc.metadata.get('rule_id', 'unknown'),
                    'rule_text': rule_doc.page_content,
                    'similarity_score': round(similarity, 3),
                    'comment': comment_text,
                    'explanation': None
                }
                
                # Generate LLM explanation if available
                if self.llm:
                    violation_data['explanation'] = self.generate_violation_explanation(
                        rule_doc.page_content, comment_text, similarity
                    )
                
                violations.append(violation_data)

        #process custom rules 
        for rule_doc, similarity_score in search_results['custom']:
            similarity = 1 - similarity_score
            
            if similarity > SIMILARITY_THRESHOLD:
                violation_data = {
                    'rule_type': 'custom',
                    'rule_id': rule_doc.metadata.get('rule_id', 'unknown'),
                    'rule_text': rule_doc.page_content,
                    'similarity_score': round(similarity, 3),
                    'comment': comment_text,
                    'explanation': None
                }
                
                if self.llm:
                    violation_data['explanation'] = self.generate_violation_explanation(
                        rule_doc.page_content, comment_text, similarity
                    )
                
                violations.append(violation_data)
        return violations 

    def generate_violation_explanation(self,rule_text,comment_text,similarity_score):
        """generate the explanation for the comment being flagged"""
        try:
            explanation=self.create_explanation_chain.run(
                rule_text=rule_text,
                comment_text=comment_text,
                similarity_score=similarity_score
            )
            return explanation.strip()
        except Exception as e:
            print(f"❌ Error generating explanation: {e}")
            return f"Explanation unavailable (Error: {str(e)})"

    
    
    def process_multiple_comments(self, comments):
        """Process multiple comments using LangChain pipeline"""
        results = {
            'total_comments': len(comments),
            'violations_found': 0,
            'violations': [],
            'processed_at': datetime.now().isoformat(),
            'rule_counts': self.rule_embedder.get_rule_count(),
            'llm_provider': self._get_llm_provider()
        }
        
        for comment_data in comments:
            violations = self.check_comment_violation(comment_data['body'])
            
            if violations:
                results['violations_found'] += 1
                for violation in violations:
                    violation.update({
                        'comment_id': comment_data['id'],
                        'author': comment_data['author'],
                        'subreddit': comment_data['subreddit'],
                        'permalink': comment_data.get('permalink', ''),
                        'timestamp': datetime.now().isoformat()
                    })
                    results['violations'].append(violation)
        
        return results


    def start_real_time_monitoring(self, subreddit_name, custom_rules=None):
        """Start real-time monitoring and return JSON results"""
        if custom_rules:
            self.set_custom_rules(custom_rules)
        
        def process_comment(comment_data):
            violations = self.check_comment_violation(comment_data['body'])
            
            if violations:
                # Create JSON response for each violation
                violation_response = {
                    'status': 'violation_detected',
                    'violation_data': {
                        'author': comment_data['author'],
                        'subreddit': comment_data['subreddit'],
                        'comment_text': comment_data['body'],
                        'comment_id': comment_data['id'],
                        'permalink': comment_data.get('permalink', ''),
                        'timestamp': datetime.now().isoformat(),
                        'violations': violations
                    }
                }
                # Print JSON for frontend consumption
                print(json.dumps(violation_response, indent=2))
            else:
                # JSON response for clean comments (optional)
                clean_response = {
                    'status': 'clean_comment',
                    'comment_data': {
                        'author': comment_data['author'],
                        'subreddit': comment_data['subreddit'],
                        'comment_id': comment_data['id'],
                        'timestamp': datetime.now().isoformat()
                    }
                }
                # Uncomment below if you want to see clean comments in JSON
                # print(json.dumps(clean_response, indent=2))
        
        print(f"🔍 Starting Groq-powered monitoring of r/{subreddit_name}")
        print(f"🤖 Using model: {llm_model}")
        self.reddit_client.stream_comments(subreddit_name, process_comment)

    def batch_analyze_subreddit(self, subreddit_name, limit=50, custom_rules=None):
        """Batch analyze comments and return JSON results"""
        if custom_rules:
            self.set_custom_rules(custom_rules)
        
        comments = self.reddit_client.get_live_comments(subreddit_name, limit=limit)
        results = self.process_multiple_comments(comments)
        return results



    def analyze_single_comment(self, comment_text, custom_rules=None):
        """Analyze a single comment and return JSON results"""
        if custom_rules:
            self.set_custom_rules(custom_rules)
        
        violations = self.check_comment_violation(comment_text)
        
        result = {
            'status': 'success',
            'comment_text': comment_text,
            'violations_found': len(violations),
            'violations': violations,
            'analyzed_at': datetime.now().isoformat(),
            'similarity_threshold': SIMILARITY_THRESHOLD
        }
        
        return json.dumps(result, indent=2)