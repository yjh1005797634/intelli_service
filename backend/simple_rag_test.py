# -*- coding: utf-8 -*-
"""
Simple RAG Test - No embedding model, use keyword matching
"""

import os
import sys
import glob
import re
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Direct path configuration
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DOCS_DIR = os.path.join(BASE_DIR, "docs", "vue_docs")

# API configuration - read from .env file directly
env_path = os.path.join(BASE_DIR, ".env")
DEEPSEEK_API_KEY = "sk-ec470bf77bde4948b0925ad99f031394"

if os.path.exists(env_path):
    with open(env_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line.startswith('DEEPSEEK_API_KEY='):
                DEEPSEEK_API_KEY = line.split('=', 1)[1].strip()
                break

DEEPSEEK_BASE_URL = "https://api.deepseek.com/v1"
DEEPSEEK_CHAT_MODEL = "deepseek-chat"

# RAG configuration
RAG_CHUNK_SIZE = 800
RAG_TOP_K = 3

# Import OpenAI
try:
    import openai
except ImportError:
    print("Error: OpenAI library not installed. Please install with: pip install openai==0.28.1")
    sys.exit(1)

def load_vue_documents():
    """Load Vue documents"""
    logger.info(f"Loading Vue documents from: {DOCS_DIR}")
    
    if not os.path.exists(DOCS_DIR):
        logger.error(f"Document path does not exist: {DOCS_DIR}")
        return []
    
    # Find all markdown files
    md_files = glob.glob(os.path.join(DOCS_DIR, "**/*.md"), recursive=True)
    
    logger.info(f"Found {len(md_files)} markdown files")
    
    documents = []
    for file_path in md_files:  # Load ALL files
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                documents.append({
                    'content': content,
                    'metadata': {'source': file_path}
                })
        except Exception as e:
            logger.warning(f"Cannot read file {file_path}: {e}")
    
    logger.info(f"Successfully loaded {len(documents)} documents")
    return documents

def split_documents(documents):
    """Split documents into chunks"""
    logger.info("Splitting documents...")
    
    texts = []
    for doc in documents:
        content = doc['content']
        metadata = doc['metadata']
        
        # Simple split by sections (headers)
        sections = re.split(r'\n#+\s+', content)
        
        for section in sections:
            if section.strip() and len(section.strip()) > 50:  # Only keep meaningful sections
                texts.append({
                    'content': section.strip(),
                    'metadata': metadata.copy()
                })
    
    logger.info(f"Document splitting completed, total {len(texts)} text chunks")
    return texts

def extract_keywords(text):
    """Extract keywords from text"""
    # Simple keyword extraction: get words that appear frequently
    words = re.findall(r'\b\w{3,}\b', text.lower())
    
    # Common words to exclude
    stop_words = {'the', 'and', 'for', 'with', 'this', 'that', 'from', 'have', 'has', 'are', 'was', 'were', 'will', 'can', 'not', 'but', 'what', 'how', 'why', 'when', 'where', 'which', 'who', 'you', 'your', 'they', 'their', 'there', 'been', 'being', 'into', 'through', 'during', 'before', 'after', 'above', 'below', 'between', 'under', 'over', 'again', 'further', 'then', 'once', 'here', 'there', 'when', 'where', 'why', 'how', 'all', 'any', 'both', 'each', 'few', 'more', 'most', 'other', 'some', 'such', 'no', 'nor', 'not', 'only', 'own', 'same', 'so', 'than', 'too', 'very', 's', 't', 'can', 'will', 'just', 'don', 'should', 'now'}
    
    keywords = [word for word in words if word not in stop_words]
    return set(keywords[:10])  # Return top 10 keywords

def search_relevant_documents(texts, query, k=3):
    """Search for relevant documents using keyword matching"""
    # Extract keywords from query
    query_keywords = extract_keywords(query)
    
    # Calculate relevance score for each document
    scores = []
    for text in texts:
        doc_keywords = extract_keywords(text['content'])
        
        # Simple keyword matching score
        common_keywords = query_keywords.intersection(doc_keywords)
        score = len(common_keywords)
        
        # Bonus for exact matches in content
        for keyword in query_keywords:
            if keyword in text['content'].lower():
                score += 1
        
        scores.append((score, text))
    
    # Sort by score
    scores.sort(key=lambda x: x[0], reverse=True)
    
    # Return top k most relevant documents
    return [doc for score, doc in scores[:k] if score > 0]

def generate_answer(query, context_docs):
    """Generate answer based on context"""
    # Build context
    context = "\n\n".join([doc['content'] for doc in context_docs])
    
    # Build prompt
    prompt = f"""
You are a Vue.js expert. Please answer the user's question based on the provided document content.
If there is no relevant information in the document, please clearly state it and do not make up answers.

Relevant document content:
{context}

User question: {query}

Please answer the question based on the above document content:
"""
    
    try:
        # Configure OpenAI for DeepSeek
        openai.api_key = DEEPSEEK_API_KEY
        openai.api_base = DEEPSEEK_BASE_URL
        
        response = openai.ChatCompletion.create(
            model=DEEPSEEK_CHAT_MODEL,
            messages=[
                {"role": "user", "content": prompt}
            ],
            max_tokens=1000,
            temperature=0.1
        )
        return response['choices'][0]['message']['content']
    except Exception as e:
        logger.error(f"Failed to generate answer: {e}")
        return "Sorry, an error occurred while generating the answer."

def interactive_qa(texts):
    """Interactive Q&A"""
    print("\n=== Vue.js Simple RAG Q&A System ===")
    print("Enter Vue-related questions, enter 'quit' to exit")
    print("="*50)
    
    while True:
        question = input("\nPlease enter your question: ")
        
        if question.lower() in ['quit', 'exit', '退出']:
            print("Thank you for using!")
            break
        
        if not question.strip():
            print("Please enter a valid question")
            continue
        
        try:
            # Search for relevant documents
            logger.info(f"Searching for relevant documents...")
            context_docs = search_relevant_documents(texts, question, RAG_TOP_K)
            
            if not context_docs:
                print("Sorry, no relevant documents found. Trying to answer without context...")
                # Try without context
                context_docs = texts[:2]  # Use first 2 documents as fallback
            
            # Generate answer
            logger.info(f"Generating answer...")
            answer = generate_answer(question, context_docs)
            
            # Display answer
            print(f"\nAnswer: {answer}")
            
            # Display source documents
            print("\nReference documents:")
            for i, doc in enumerate(context_docs):
                source = doc['metadata'].get('source', 'Unknown')
                print(f"  {i+1}. {source}")
            
        except Exception as e:
            logger.error(f"Error processing question: {e}")
            print(f"Sorry, an error occurred: {e}")

def main():
    """Main function"""
    print("🚀 Starting Simple RAG Test System...")
    
    # Check API key
    if not DEEPSEEK_API_KEY:
        print("❌ Error: DeepSeek API key not found. Please check your .env file.")
        return
    
    print("✅ API key found")
    
    # 1. Load documents (limited to 10 files for testing)
    print("\n1. Loading documents...")
    documents = load_vue_documents()
    if not documents:
        print("❌ Document loading failed")
        return
    print(f"   ✅ Loaded {len(documents)} documents")
    
    # 2. Split documents
    print("\n2. Splitting documents...")
    texts = split_documents(documents)
    print(f"   ✅ Got {len(texts)} text chunks")
    
    # 3. Start interactive Q&A
    print("\n3. Starting interactive Q&A...")
    interactive_qa(texts)

if __name__ == "__main__":
    main()