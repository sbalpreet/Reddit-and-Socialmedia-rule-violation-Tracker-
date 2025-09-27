import praw 
from praw.models import Comment 
import time 
from config import *

class RedditClient:
    def __init__(self):
        self.reddit=praw.reddit(
            client_id=Reddit_config["client_id"],
            client_secret=Reddit_config["client_secret"],
            user_agent=Reddit_config["user_agent"]
        )
        print(f"✅ Connected to Reddit as: {self.reddit.user.me()}")
        
    def get_live_comments(self,subreddit_name,limit=10):
         """Get live comments from a subreddit"""
         subreddit=self.reddit.subreddit(subreddit_name)


         comments=[]
         try:
            for comment in subreddit.comments(limit=limit):
                comments_data={
                    'id': comment.id,
                    'author': str(comment.author),
                    'body': comment.body,
                    'subreddit': str(comment.subreddit),
                    'created_utc': comment.created_utc,
                    'score': comment.score,
                    'permalink': comment.permalink,
                    'is_submitter': comment.is_submitter
                }
                comments.append(comments_data)

            print(f"✅ Fetched {len(comments)} comments from r/{subreddit_name}")
            return comments

         except Exception as e:
            print(f"❌ Error fetching comments: {e}")
            return []

    
    def stream_comments(self, subreddit_name, callback_function, limit=None):
        """Stream comments in real-time"""
        subreddit = self.reddit.subreddit(subreddit_name)
        
        print(f"🎯 Starting real-time monitoring of r/{subreddit_name}")
        
        try:
            for comment in subreddit.stream.comments():
                comment_data = {
                    'id': comment.id,
                    'author': str(comment.author),
                    'body': comment.body,
                    'subreddit': str(comment.subreddit),
                    'created_utc': comment.created_utc,
                    'score': comment.score,
                    'permalink': comment.permalink
                }
                
                # Pass comment to callback function for processing
                callback_function(comment_data)
                
                if limit and len(comment_data) >= limit:
                    break
                    
        except KeyboardInterrupt:
            print("⏹️ Stopping comment stream...")
        except Exception as e:
            print(f"❌ Error in comment stream: {e}")


    def get_comments_from_post(self, post_url, limit=50):
        """Get comments from a specific post"""
        try:
            submission = self.reddit.submission(url=post_url)
            submission.comments.replace_more(limit=0)
            
            comments = []
            for comment in submission.comments.list():
                if isinstance(comment, Comment):
                    comment_data = {
                        'id': comment.id,
                        'author': str(comment.author),
                        'body': comment.body,
                        'subreddit': str(comment.subreddit),
                        'created_utc': comment.created_utc,
                        'score': comment.score,
                        'permalink': comment.permalink
                    }
                    comments.append(comment_data)
            
            print(f"✅ Fetched {len(comments)} comments from post")
            return comments
            
        except Exception as e:
            print(f"❌ Error fetching comments from post: {e}")
            return []

    