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

# Performance optimization
QUERY_CACHE = {}
MAX_CACHE_SIZE = 100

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
    """Extract keywords from text with improved algorithm"""
    # Improved keyword extraction with frequency weighting
    words = re.findall(r'\b\w{3,}\b', text.lower())
    
    # Extended stop words list
    stop_words = {
        'the', 'and', 'for', 'with', 'this', 'that', 'from', 'have', 'has', 'are', 
        'was', 'were', 'will', 'can', 'not', 'but', 'what', 'how', 'why', 'when', 
        'where', 'which', 'who', 'you', 'your', 'they', 'their', 'there', 'been', 
        'being', 'into', 'through', 'during', 'before', 'after', 'above', 'below', 
        'between', 'under', 'over', 'again', 'further', 'then', 'once', 'here', 
        'there', 'when', 'where', 'why', 'how', 'all', 'any', 'both', 'each', 
        'few', 'more', 'most', 'other', 'some', 'such', 'no', 'nor', 'not', 'only', 
        'own', 'same', 'so', 'than', 'too', 'very', 's', 't', 'can', 'will', 'just', 
        'don', 'should', 'now', 'also', 'like', 'just', 'get', 'use', 'using', 
        'used', 'using', 'make', 'makes', 'made', 'take', 'takes', 'took', 'see', 
        'saw', 'let', 'lets', 'may', 'might', 'could', 'would', 'should', 'must',
        'shall', 'well', 'even', 'still', 'yet', 'already', 'ever', 'never', 'always'
    }
    
    # Calculate word frequency
    word_freq = {}
    for word in words:
        if word not in stop_words:
            word_freq[word] = word_freq.get(word, 0) + 1
    
    # Sort by frequency and return top 15 keywords
    sorted_keywords = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
    return set([word for word, freq in sorted_keywords[:15]])

def semantic_expansion(query_keywords):
    """Expand query keywords with semantic synonyms"""
    expanded_keywords = set(query_keywords)
    
    # Vue.js specific semantic mapping
    semantic_map = {
        '组件': ['component', 'components', '内置组件', 'built-in', 'vue组件'],
        '实例': ['instance', 'create', '应用实例', 'app', 'application'],
        '指令': ['directive', 'directives', 'v-', 'vue指令'],
        '属性': ['property', 'properties', 'prop', 'props', 'attribute', 'attributes'],
        '方法': ['method', 'methods', 'function', 'functions'],
        '生命周期': ['lifecycle', 'lifecycles', '生命周期钩子', 'hooks'],
        '响应式': ['reactive', 'reactivity', '响应式系统', 'ref', 'reactive'],
        '路由': ['router', 'routing', 'vue-router', '导航'],
        '状态': ['state', 'states', '状态管理', 'vuex', 'pinia'],
        '模板': ['template', 'templates', 'html模板', 'vue模板']
    }
    
    # Add semantic synonyms
    for keyword in query_keywords:
        for chinese_key, english_values in semantic_map.items():
            if keyword == chinese_key or keyword in chinese_key:
                expanded_keywords.update(english_values)
        
        # Add common technical variations
        if keyword.endswith('s') and len(keyword) > 3:
            expanded_keywords.add(keyword[:-1])  # plural to singular
        elif len(keyword) > 3:
            expanded_keywords.add(keyword + 's')  # singular to plural
    
    return expanded_keywords

def remove_duplicate_documents(scores):
    """Remove duplicate documents based on content similarity"""
    unique_docs = []
    seen_contents = set()
    
    for score, doc in scores:
        # Create a content fingerprint (first 100 chars)
        content_fingerprint = doc['content'][:100].strip().lower()
        
        if content_fingerprint not in seen_contents:
            seen_contents.add(content_fingerprint)
            unique_docs.append((score, doc))
    
    return unique_docs

def is_vue_related_question(query):
    """Check if the question is Vue.js related"""
    vue_keywords = {
        'vue', '组件', 'component', '指令', 'directive', '实例', 'instance',
        '响应式', 'reactive', '生命周期', 'lifecycle', '路由', 'router',
        '状态', 'state', '模板', 'template', '属性', 'property', '方法', 'method',
        'v-', 'createapp', 'vuex', 'pinia', 'composition', '选项', 'option'
    }
    
    query_lower = query.lower()
    query_keywords = extract_keywords(query)
    
    # Check for Vue-specific keywords
    if any(keyword in query_lower for keyword in vue_keywords):
        return True
    
    # Check keyword intersection
    if vue_keywords.intersection(query_keywords):
        return True
    
    return False

def build_keyword_index(texts):
    """Build keyword index for faster searching"""
    keyword_index = {}
    
    for i, text in enumerate(texts):
        keywords = extract_keywords(text['content'])
        for keyword in keywords:
            if keyword not in keyword_index:
                keyword_index[keyword] = []
            keyword_index[keyword].append(i)
    
    return keyword_index

def search_relevant_documents_fast(texts, keyword_index, query, k=5):
    """Fast search using pre-built keyword index"""
    logger.info(f"Fast searching for: {query}")
    
    # Extract keywords from query
    query_keywords = extract_keywords(query)
    expanded_keywords = semantic_expansion(query_keywords)
    
    # Find documents containing query keywords
    candidate_indices = set()
    for keyword in expanded_keywords:
        if keyword in keyword_index:
            candidate_indices.update(keyword_index[keyword])
    
    # If no candidates found, use fallback
    if not candidate_indices:
        logger.warning("No keyword matches, using fallback")
        candidate_indices = set(range(min(50, len(texts))))  # Use first 50 documents
    
    # Calculate scores only for candidate documents
    scores = []
    for idx in candidate_indices:
        text = texts[idx]
        doc_keywords = extract_keywords(text['content'])
        
        # Calculate relevance score
        common_keywords = expanded_keywords.intersection(doc_keywords)
        score = len(common_keywords) * 3
        
        content_lower = text['content'].lower()
        for keyword in expanded_keywords:
            if keyword in content_lower:
                score += 2
                if f' {keyword} ' in content_lower:
                    score += 1
        
        if any(keyword in text.get('metadata', {}).get('source', '').lower() for keyword in expanded_keywords):
            score += 5
        
        content_length = len(text['content'])
        if content_length > 500:
            score += 1
        
        scores.append((score, text))
    
    # Remove duplicates and sort
    unique_scores = remove_duplicate_documents(scores)
    unique_scores.sort(key=lambda x: x[0], reverse=True)
    
    top_docs = [doc for score, doc in unique_scores[:k] if score > 0]
    
    if not top_docs and len(unique_scores) > 0:
        top_docs = [doc for score, doc in unique_scores[:2]]
    
    logger.info(f"Found {len(top_docs)} relevant documents")
    return top_docs

def search_relevant_documents(texts, query, k=5):
    """Search with caching and performance optimization"""
    # Check cache first
    cache_key = query.lower().strip()
    if cache_key in QUERY_CACHE:
        logger.info("Using cached results")
        return QUERY_CACHE[cache_key]
    
    # Check question type
    if not is_vue_related_question(query):
        logger.info("Non-Vue question detected")
        # Return empty for non-Vue questions
        result = []
    else:
        # Use fast search with pre-built index
        if not hasattr(search_relevant_documents, 'keyword_index'):
            search_relevant_documents.keyword_index = build_keyword_index(texts)
        
        result = search_relevant_documents_fast(texts, search_relevant_documents.keyword_index, query, k)
    
    # Update cache
    if len(QUERY_CACHE) >= MAX_CACHE_SIZE:
        # Remove oldest entry
        oldest_key = next(iter(QUERY_CACHE))
        del QUERY_CACHE[oldest_key]
    
    QUERY_CACHE[cache_key] = result
    return result

def generate_answer(query, context_docs):
    """Generate appropriate answer based on question type and context"""
    
    # Check if this is a Vue-related question
    is_vue_question = is_vue_related_question(query)
    
    if not is_vue_question:
        # For non-Vue questions, use a general prompt
        prompt = f"""
你是一个友好的AI助手。请回答用户的日常问题。

用户问题：{query}

请以友好、自然的方式回答：
"""
    elif not context_docs:
        # Vue question but no relevant documents found
        prompt = f"""
你是一个Vue.js技术专家。用户询问了Vue.js相关的问题，但在知识库中没有找到直接相关的信息。

用户问题：{query}

请诚实地告知用户：这个问题超出了当前知识库的范围，并建议用户查阅Vue.js官方文档或提出更具体的技术问题。
"""
    else:
        # Vue question with relevant documents
        context_parts = []
        for i, doc in enumerate(context_docs, 1):
            source = doc['metadata'].get('source', 'Unknown')
            filename = os.path.basename(source)
            context_parts.append(f"=== Reference {i}: {filename} ===\n{doc['content']}")
        
        context = "\n\n".join(context_parts)
        
        prompt = f"""
你是一个专业的Vue.js技术专家。请基于提供的文档内容，全面、准确地回答用户的问题。

要求：
1. 如果文档中有相关信息，请提供详细、完整的回答
2. 如果文档中没有相关信息，请明确说明，不要编造答案
3. 回答要结构化、条理清晰，包含具体的示例和代码
4. 如果可能，提供最佳实践和使用建议
5. 保持专业、准确的技术风格

提供的相关文档内容：
{context}

用户问题：{query}

请基于以上文档内容提供专业、全面的回答：
"""
    
    # Add timing for performance monitoring
    import time
    start_time = time.time()
    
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
        
        answer_time = time.time() - start_time
        logger.info(f"Answer generated in {answer_time:.2f} seconds")
        
        return response['choices'][0]['message']['content']
    except Exception as e:
        logger.error(f"Failed to generate answer: {e}")
        return "抱歉，生成回答时出现了错误。请稍后重试。"
    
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

def display_references(context_docs):
    """Display reference documents in a formatted way"""
    print("\n📚 参考文档：")
    for i, doc in enumerate(context_docs, 1):
        source = doc['metadata'].get('source', 'Unknown')
        filename = os.path.basename(source)
        print(f"   {i}. {filename}")

def interactive_qa(texts):
    """Enhanced interactive Q&A with better display"""
    print("\n🚀 Vue.js RAG 智能问答系统")
    print("=" * 60)
    print("💡 系统已加载 82 个Vue.js文档，共 813 个文本片段")
    print("💬 请输入Vue.js相关问题，输入 'quit' 或 '退出' 结束")
    print("=" * 60)
    
    question_count = 0
    
    while True:
        question = input(f"\n❓ 问题 [{question_count + 1}]: ")
        
        if question.lower() in ['quit', 'exit', '退出']:
            print("\n🙏 感谢使用Vue.js RAG问答系统！")
            break
        
        if not question.strip():
            print("⚠️  请输入有效的问题")
            continue
        
        question_count += 1
        
        try:
            print(f"\n🔍 正在搜索相关文档...")
            context_docs = search_relevant_documents(texts, question, RAG_TOP_K)
            
            if not context_docs:
                print("⚠️  未找到相关文档，尝试基于通用知识回答...")
                context_docs = texts[:2]
            
            print(f"✅ 找到 {len(context_docs)} 个相关文档")
            
            print(f"\n🤖 正在生成回答...")
            answer = generate_answer(question, context_docs)
            
            # Display answer with better formatting
            print(f"\n💡 回答：")
            print("-" * 60)
            print(answer)
            print("-" * 60)
            
            # Display references
            display_references(context_docs)
            
        except Exception as e:
            logger.error(f"Error during Q&A: {e}")
            print(f"❌ 发生错误: {e}")
            print("请重新输入问题或检查网络连接")
            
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