import os
from dotenv import load_dotenv

load_dotenv()
Reddit_config={
    "client_id":os.getenv("REDDIT_CLIENT_ID"),
    "client_secret":os.getenv("CLIENT_SECRET"),
    "user_agent":os.getenv("REDDIT_USER_AGENT"),

}

llm_model="llama3-8b-8192"
LLM_MODEL = llm_model  # Alias for consistency

# Groq API Configuration
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

EMBEDDING_MODEL="sentence-transformers/all-MiniLM-L6-v2"
SIMILARITY_THRESHOLD = 0.6

# ChromaDB Configuration
CHROMA_PATH = "./chroma_db"
GLOBAL_RULES_COLLECTION = "global_rules"
CUSTOM_RULES_COLLECTION = "custom_rules"

# File Paths
GLOBAL_RULES_FILE = "Key Global Rules.docx"
