from langchain_chroma.vectorstores import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.documents import Document
from langchain.text_splitter import CharacterTextSplitter
import os
from config import *
 

class RuleEmbedder:
    def __init__(self):
        self.embedding_model=HuggingFaceEmbeddings(
            model_name=EMBEDDING_MODEL,
            model_kwargs={'device':'cpu'},
            encode_kwargs={'normalize_embeddings': True}

        )

        self.global_rules_vectorstore = Chroma(
            collection_name=GLOBAL_RULES_COLLECTION,
            embedding_function=self.embedding_model,
            persist_directory=CHROMA_PATH
        )
        
        self.custom_rules_vectorstore = Chroma(
            collection_name=CUSTOM_RULES_COLLECTION,
            embedding_function=self.embedding_model,
            persist_directory=CHROMA_PATH
        )

        self.text_splitter = CharacterTextSplitter(
            separator="\n",
            chunk_size=1000,
            chunk_overlap=0
        )

    def load_global_rules(self, file_path=GLOBAL_RULES_FILE):
        """Load global rules from a .txt or .docx document as plain texts.

        - .txt: each non-empty line is considered a rule (ignores lines starting with '#')
        - .docx: each non-empty paragraph is considered a rule
        """
        try:
            _, ext = os.path.splitext(file_path)
            ext = ext.lower()

            if ext == ".docx":
                try:
                    from docx import Document as DocxDocument
                except ImportError:
                    print("❌ python-docx is not installed. Please install it to read .docx files.")
                    return []

                doc = DocxDocument(file_path)
                lines = [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]
                rules = [line for line in lines if line and not line.startswith('#')]
            else:
                with open(file_path, 'r', encoding='utf-8') as file:
                    rules_text = file.read()
                rules = [rule.strip() for rule in rules_text.split('\n') if rule.strip() and not rule.startswith('#')]

            # Create LangChain Documents
            rules_docs = []
            for i, rule in enumerate(rules):
                doc = Document(
                    page_content=rule,
                    metadata={
                        "rule_id": f"global_rule_{i}",
                        "rule_type": "global",
                        "source": "global_rules"
                    }
                )
                rules_docs.append(doc)

            # Add to ChromaDB using LangChain
            if rules_docs:
                self.global_rules_vectorstore.add_documents(rules_docs)
                self.global_rules_vectorstore.persist()
                print(f"✅ Loaded {len(rules_docs)} global rules from {file_path}")
                return rules_docs
            else:
                print("❌ No rules found in file")
                return []

        except FileNotFoundError:
            print(f"❌ Global rules file not found: {file_path}")
            return []
    



    def add_custom_rules(self, custom_rules):
        """Add user-specific custom rules coming directly from the frontend input.

        Accepts a single string or a list of strings. Stores them as raw texts
        with per-text metadata instead of constructing Document objects.
        """
        if not custom_rules:
            return []

        # Normalize to list of strings
        if isinstance(custom_rules, str):
            rules_texts = [custom_rules]
        else:
            rules_texts = list(custom_rules)

        metadatas = [
            {"rule_id": f"custom_rule_{i}", "rule_type": "custom", "source": "user_defined"}
            for i, _ in enumerate(rules_texts)
        ]

        self.custom_rules_vectorstore.add_texts(texts=rules_texts, metadatas=metadatas)
        self.custom_rules_vectorstore.persist()

        print(f"✅ Added {len(rules_texts)} custom rules (as texts)")
        return rules_texts

    def search_similar_rules(self, query_text, n_results=3):
        """Search for similar rules using LangChain's similarity search"""
        # Search in global rules
        global_results = self.global_rules_vectorstore.similarity_search_with_score(
            query_text, 
            k=n_results
        )
        
        # Search in custom rules
        custom_results = self.custom_rules_vectorstore.similarity_search_with_score(
            query_text, 
            k=n_results
        )
        
        return {
            'global': global_results,
            'custom': custom_results
        }
