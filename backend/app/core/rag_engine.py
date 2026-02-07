"""
RAG引擎核心 - 集成到智能客服系统
"""

import os
import sys
import glob
import re
import logging
import time
from typing import List, Dict, Any, Optional

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# 导入OpenAI
import openai

class RAGEngine:
    """RAG引擎，支持Vue.js技术问答"""
    
    def __init__(self):
        self.base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.docs_dir = os.path.join(self.base_dir, "docs", "vue_docs")
        self.texts = []
        self.keyword_index = {}
        self.query_cache = {}
        self.max_cache_size = 100
        
        # API配置
        self.deepseek_api_key = "sk-ec470bf77bde4948b0925ad99f031394"
        self.deepseek_base_url = "https://api.deepseek.com/v1"
        self.deepseek_chat_model = "deepseek-chat"
        
        # 从.env文件读取配置（如果存在）
        env_path = os.path.join(self.base_dir, ".env")
        if os.path.exists(env_path):
            with open(env_path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line.startswith('DEEPSEEK_API_KEY='):
                        self.deepseek_api_key = line.split('=', 1)[1].strip()
                        break
        
        # 初始化RAG系统
        self._initialize_rag_system()
    
    def _initialize_rag_system(self):
        """初始化RAG系统"""
        logger.info("正在初始化RAG引擎...")
        
        # 加载文档
        self.texts = self._load_vue_documents()
        logger.info(f"成功加载 {len(self.texts)} 个文本片段")
        
        # 构建关键词索引
        self.keyword_index = self._build_keyword_index(self.texts)
        logger.info("关键词索引构建完成")
        
        logger.info("RAG引擎初始化完成")
    
    def _load_vue_documents(self) -> List[Dict[str, Any]]:
        """加载Vue文档"""
        if not os.path.exists(self.docs_dir):
            logger.error(f"文档路径不存在: {self.docs_dir}")
            return []
        
        md_files = glob.glob(os.path.join(self.docs_dir, "**/*.md"), recursive=True)
        logger.info(f"找到 {len(md_files)} 个Markdown文件")
        
        documents = []
        for file_path in md_files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    documents.append({
                        'content': content,
                        'metadata': {'source': file_path}
                    })
            except Exception as e:
                logger.warning(f"无法读取文件 {file_path}: {e}")
        
        # 分割文档
        return self._split_documents(documents)
    
    def _split_documents(self, documents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """分割文档为文本片段"""
        texts = []
        for doc in documents:
            content = doc['content']
            metadata = doc['metadata']
            
            # 按章节分割
            sections = re.split(r'\n#+\s+', content)
            
            for section in sections:
                if section.strip() and len(section.strip()) > 50:
                    texts.append({
                        'content': section.strip(),
                        'metadata': metadata.copy()
                    })
        
        return texts
    
    def _build_keyword_index(self, texts: List[Dict[str, Any]]) -> Dict[str, List[int]]:
        """构建关键词索引"""
        keyword_index = {}
        
        for i, text in enumerate(texts):
            keywords = self._extract_keywords(text['content'])
            for keyword in keywords:
                if keyword not in keyword_index:
                    keyword_index[keyword] = []
                keyword_index[keyword].append(i)
        
        return keyword_index
    
    def _extract_keywords(self, text: str) -> set:
        """提取关键词"""
        words = re.findall(r'\b\w{3,}\b', text.lower())
        
        stop_words = {
            'the', 'and', 'for', 'with', 'this', 'that', 'from', 'have', 'has', 'are',
            'was', 'were', 'will', 'can', 'not', 'but', 'what', 'how', 'why', 'when',
            'where', 'which', 'who', 'you', 'your', 'they', 'their', 'there', 'been',
            'being', 'into', 'through', 'during', 'before', 'after', 'above', 'below',
            'between', 'under', 'over', 'again', 'further', 'then', 'once', 'here',
            'there', 'when', 'where', 'why', 'how', 'all', 'any', 'both', 'each',
            'few', 'more', 'most', 'other', 'some', 'such', 'no', 'nor', 'not', 'only'
        }
        
        word_freq = {}
        for word in words:
            if word not in stop_words:
                word_freq[word] = word_freq.get(word, 0) + 1
        
        sorted_keywords = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
        return set([word for word, freq in sorted_keywords[:15]])
    
    def _is_vue_related_question(self, query: str) -> bool:
        """检查是否为Vue相关的问题"""
        vue_keywords = {
            'vue', '组件', 'component', '指令', 'directive', '实例', 'instance',
            '响应式', 'reactive', '生命周期', 'lifecycle', '路由', 'router',
            '状态', 'state', '模板', 'template', '属性', 'property', '方法', 'method',
            'v-', 'createapp', 'vuex', 'pinia', 'composition', '选项', 'option'
        }
        
        query_lower = query.lower()
        query_keywords = self._extract_keywords(query)
        
        if any(keyword in query_lower for keyword in vue_keywords):
            return True
        
        if vue_keywords.intersection(query_keywords):
            return True
        
        return False
    
    def _search_relevant_documents(self, query: str, k: int = 5) -> List[Dict[str, Any]]:
        """搜索相关文档"""
        # 检查缓存
        cache_key = query.lower().strip()
        if cache_key in self.query_cache:
            return self.query_cache[cache_key]
        
        # 检查问题类型
        if not self._is_vue_related_question(query):
            result = []
        else:
            # 快速搜索
            query_keywords = self._extract_keywords(query)
            expanded_keywords = self._semantic_expansion(query_keywords)
            
            candidate_indices = set()
            for keyword in expanded_keywords:
                if keyword in self.keyword_index:
                    candidate_indices.update(self.keyword_index[keyword])
            
            if not candidate_indices:
                candidate_indices = set(range(min(50, len(self.texts))))
            
            scores = []
            for idx in candidate_indices:
                text = self.texts[idx]
                doc_keywords = self._extract_keywords(text['content'])
                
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
            
            # 去重和排序
            unique_scores = self._remove_duplicate_documents(scores)
            unique_scores.sort(key=lambda x: x[0], reverse=True)
            
            result = [doc for score, doc in unique_scores[:k] if score > 0]
            
            if not result and len(unique_scores) > 0:
                result = [doc for score, doc in unique_scores[:2]]
        
        # 更新缓存
        if len(self.query_cache) >= self.max_cache_size:
            oldest_key = next(iter(self.query_cache))
            del self.query_cache[oldest_key]
        
        self.query_cache[cache_key] = result
        return result
    
    def _semantic_expansion(self, query_keywords: set) -> set:
        """语义扩展"""
        expanded_keywords = set(query_keywords)
        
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
        
        for keyword in query_keywords:
            for chinese_key, english_values in semantic_map.items():
                if keyword == chinese_key or keyword in chinese_key:
                    expanded_keywords.update(english_values)
        
        return expanded_keywords
    
    def _remove_duplicate_documents(self, scores: List) -> List:
        """去除重复文档"""
        unique_docs = []
        seen_contents = set()
        
        for score, doc in scores:
            content_fingerprint = doc['content'][:100].strip().lower()
            if content_fingerprint not in seen_contents:
                seen_contents.add(content_fingerprint)
                unique_docs.append((score, doc))
        
        return unique_docs
    
    def query(self, question: str, mode: str = "rag") -> Dict[str, Any]:
        """查询接口"""
        start_time = time.time()
        
        try:
            if mode == "rag":
                # RAG模式
                context_docs = self._search_relevant_documents(question)
                is_vue_question = self._is_vue_related_question(question)
                
                if not is_vue_question:
                    # 非Vue问题，返回限制性回复
                    answer = "抱歉，我是专注于Vue.js技术问答的智能助手。如果您有关于Vue.js的问题，我很乐意为您解答。对于其他类型的问题，建议您咨询相关领域的专家或查阅官方文档。"
                    references = []
                elif not context_docs:
                    # Vue问题但无相关文档
                    answer = "抱歉，这个问题超出了当前Vue.js知识库的范围。建议您查阅Vue.js官方文档或提出更具体的技术问题。"
                    references = []
                else:
                    # Vue问题有相关文档
                    answer = self._generate_rag_answer(question, context_docs)
                    references = [doc['metadata']['source'] for doc in context_docs]
            else:
                # 普通模式
                answer = self._generate_general_answer(question)
                references = []
            
            processing_time = time.time() - start_time
            
            return {
                "answer": answer,
                "references": references,
                "mode": mode,
                "processing_time": f"{processing_time:.2f}秒",
                "success": True
            }
            
        except Exception as e:
            logger.error(f"查询失败: {e}")
            return {
                "answer": "抱歉，系统处理问题时出现了错误。请稍后重试。",
                "references": [],
                "mode": mode,
                "processing_time": "0.00秒",
                "success": False,
                "error": str(e)
            }
    
    def _generate_rag_answer(self, question: str, context_docs: List[Dict[str, Any]]) -> str:
        """生成RAG回答"""
        context_parts = []
        for i, doc in enumerate(context_docs, 1):
            source = doc['metadata'].get('source', 'Unknown')
            filename = os.path.basename(source)
            context_parts.append(f"=== 参考文档 {i}: {filename} ===\n{doc['content']}")
        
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

用户问题：{question}

请基于以上文档内容提供专业、全面的回答：
"""
        
        return self._call_deepseek_api(prompt)
    
    def _generate_general_answer(self, question: str) -> str:
        """生成通用回答"""
        prompt = f"""
你是一个友好的AI助手。请回答用户的日常问题。

用户问题：{question}

请以友好、自然的方式回答：
"""
        
        return self._call_deepseek_api(prompt)
    
    def _call_deepseek_api(self, prompt: str) -> str:
        """调用DeepSeek API"""
        try:
            openai.api_key = self.deepseek_api_key
            openai.api_base = self.deepseek_base_url
            
            response = openai.ChatCompletion.create(
                model=self.deepseek_chat_model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=1000,
                temperature=0.1
            )
            
            return response['choices'][0]['message']['content']
        except Exception as e:
            logger.error(f"DeepSeek API调用失败: {e}")
            return "抱歉，AI服务暂时不可用，请稍后重试。"

# 全局RAG引擎实例
rag_engine = RAGEngine()
"""
RAG引擎核心 - 集成到智能客服系统
"""

import os
import sys
import glob
import re
import logging
import time
from typing import List, Dict, Any, Optional

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# 导入OpenAI
import openai

class RAGEngine:
    """RAG引擎，支持Vue.js技术问答"""
    
    def __init__(self):
        self.base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.docs_dir = os.path.join(self.base_dir, "docs", "vue_docs")
        self.texts = []
        self.keyword_index = {}
        self.query_cache = {}
        self.max_cache_size = 100
        
        # API配置
        self.deepseek_api_key = "sk-ec470bf77bde4948b0925ad99f031394"
        self.deepseek_base_url = "https://api.deepseek.com/v1"
        self.deepseek_chat_model = "deepseek-chat"
        
        # 从.env文件读取配置（如果存在）
        env_path = os.path.join(self.base_dir, ".env")
        if os.path.exists(env_path):
            with open(env_path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line.startswith('DEEPSEEK_API_KEY='):
                        self.deepseek_api_key = line.split('=', 1)[1].strip()
                        break
        
        # 初始化RAG系统
        self._initialize_rag_system()
    
    def _initialize_rag_system(self):
        """初始化RAG系统"""
        logger.info("正在初始化RAG引擎...")
        
        # 加载文档
        self.texts = self._load_vue_documents()
        logger.info(f"成功加载 {len(self.texts)} 个文本片段")
        
        # 构建关键词索引
        self.keyword_index = self._build_keyword_index(self.texts)
        logger.info("关键词索引构建完成")
        
        logger.info("RAG引擎初始化完成")
    
    def _load_vue_documents(self) -> List[Dict[str, Any]]:
        """加载Vue文档"""
        if not os.path.exists(self.docs_dir):
            logger.error(f"文档路径不存在: {self.docs_dir}")
            return []
        
        md_files = glob.glob(os.path.join(self.docs_dir, "**/*.md"), recursive=True)
        logger.info(f"找到 {len(md_files)} 个Markdown文件")
        
        documents = []
        for file_path in md_files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    documents.append({
                        'content': content,
                        'metadata': {'source': file_path}
                    })
            except Exception as e:
                logger.warning(f"无法读取文件 {file_path}: {e}")
        
        # 分割文档
        return self._split_documents(documents)
    
    def _split_documents(self, documents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """分割文档为文本片段"""
        texts = []
        for doc in documents:
            content = doc['content']
            metadata = doc['metadata']
            
            # 按章节分割
            sections = re.split(r'\n#+\s+', content)
            
            for section in sections:
                if section.strip() and len(section.strip()) > 50:
                    texts.append({
                        'content': section.strip(),
                        'metadata': metadata.copy()
                    })
        
        return texts
    
    def _build_keyword_index(self, texts: List[Dict[str, Any]]) -> Dict[str, List[int]]:
        """构建关键词索引"""
        keyword_index = {}
        
        for i, text in enumerate(texts):
            keywords = self._extract_keywords(text['content'])
            for keyword in keywords:
                if keyword not in keyword_index:
                    keyword_index[keyword] = []
                keyword_index[keyword].append(i)
        
        return keyword_index
    
    def _extract_keywords(self, text: str) -> set:
        """提取关键词"""
        words = re.findall(r'\b\w{3,}\b', text.lower())
        
        stop_words = {
            'the', 'and', 'for', 'with', 'this', 'that', 'from', 'have', 'has', 'are',
            'was', 'were', 'will', 'can', 'not', 'but', 'what', 'how', 'why', 'when',
            'where', 'which', 'who', 'you', 'your', 'they', 'their', 'there', 'been',
            'being', 'into', 'through', 'during', 'before', 'after', 'above', 'below',
            'between', 'under', 'over', 'again', 'further', 'then', 'once', 'here',
            'there', 'when', 'where', 'why', 'how', 'all', 'any', 'both', 'each',
            'few', 'more', 'most', 'other', 'some', 'such', 'no', 'nor', 'not', 'only'
        }
        
        word_freq = {}
        for word in words:
            if word not in stop_words:
                word_freq[word] = word_freq.get(word, 0) + 1
        
        sorted_keywords = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
        return set([word for word, freq in sorted_keywords[:15]])
    
    def _is_vue_related_question(self, query: str) -> bool:
        """检查是否为Vue相关的问题"""
        vue_keywords = {
            'vue', '组件', 'component', '指令', 'directive', '实例', 'instance',
            '响应式', 'reactive', '生命周期', 'lifecycle', '路由', 'router',
            '状态', 'state', '模板', 'template', '属性', 'property', '方法', 'method',
            'v-', 'createapp', 'vuex', 'pinia', 'composition', '选项', 'option'
        }
        
        query_lower = query.lower()
        query_keywords = self._extract_keywords(query)
        
        if any(keyword in query_lower for keyword in vue_keywords):
            return True
        
        if vue_keywords.intersection(query_keywords):
            return True
        
        return False
    
    def _search_relevant_documents(self, query: str, k: int = 5) -> List[Dict[str, Any]]:
        """搜索相关文档"""
        # 检查缓存
        cache_key = query.lower().strip()
        if cache_key in self.query_cache:
            return self.query_cache[cache_key]
        
        # 检查问题类型
        if not self._is_vue_related_question(query):
            result = []
        else:
            # 快速搜索
            query_keywords = self._extract_keywords(query)
            expanded_keywords = self._semantic_expansion(query_keywords)
            
            candidate_indices = set()
            for keyword in expanded_keywords:
                if keyword in self.keyword_index:
                    candidate_indices.update(self.keyword_index[keyword])
            
            if not candidate_indices:
                candidate_indices = set(range(min(50, len(self.texts))))
            
            scores = []
            for idx in candidate_indices:
                text = self.texts[idx]
                doc_keywords = self._extract_keywords(text['content'])
                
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
            
            # 去重和排序
            unique_scores = self._remove_duplicate_documents(scores)
            unique_scores.sort(key=lambda x: x[0], reverse=True)
            
            result = [doc for score, doc in unique_scores[:k] if score > 0]
            
            if not result and len(unique_scores) > 0:
                result = [doc for score, doc in unique_scores[:2]]
        
        # 更新缓存
        if len(self.query_cache) >= self.max_cache_size:
            oldest_key = next(iter(self.query_cache))
            del self.query_cache[oldest_key]
        
        self.query_cache[cache_key] = result
        return result
    
    def _semantic_expansion(self, query_keywords: set) -> set:
        """语义扩展"""
        expanded_keywords = set(query_keywords)
        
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
        
        for keyword in query_keywords:
            for chinese_key, english_values in semantic_map.items():
                if keyword == chinese_key or keyword in chinese_key:
                    expanded_keywords.update(english_values)
        
        return expanded_keywords
    
    def _remove_duplicate_documents(self, scores: List) -> List:
        """去除重复文档"""
        unique_docs = []
        seen_contents = set()
        
        for score, doc in scores:
            content_fingerprint = doc['content'][:100].strip().lower()
            if content_fingerprint not in seen_contents:
                seen_contents.add(content_fingerprint)
                unique_docs.append((score, doc))
        
        return unique_docs
    
    def query(self, question: str, mode: str = "rag") -> Dict[str, Any]:
        """查询接口"""
        start_time = time.time()
        
        try:
            if mode == "rag":
                # RAG模式
                context_docs = self._search_relevant_documents(question)
                is_vue_question = self._is_vue_related_question(question)
                
                if not is_vue_question:
                    # 非Vue问题，返回限制性回复
                    answer = "抱歉，我是专注于Vue.js技术问答的智能助手。如果您有关于Vue.js的问题，我很乐意为您解答。对于其他类型的问题，建议您咨询相关领域的专家或查阅官方文档。"
                    references = []
                elif not context_docs:
                    # Vue问题但无相关文档
                    answer = "抱歉，这个问题超出了当前Vue.js知识库的范围。建议您查阅Vue.js官方文档或提出更具体的技术问题。"
                    references = []
                else:
                    # Vue问题有相关文档
                    answer = self._generate_rag_answer(question, context_docs)
                    references = [doc['metadata']['source'] for doc in context_docs]
            else:
                # 普通模式
                answer = self._generate_general_answer(question)
                references = []
            
            processing_time = time.time() - start_time
            
            return {
                "answer": answer,
                "references": references,
                "mode": mode,
                "processing_time": f"{processing_time:.2f}秒",
                "success": True
            }
            
        except Exception as e:
            logger.error(f"查询失败: {e}")
            return {
                "answer": "抱歉，系统处理问题时出现了错误。请稍后重试。",
                "references": [],
                "mode": mode,
                "processing_time": "0.00秒",
                "success": False,
                "error": str(e)
            }
    
    def _generate_rag_answer(self, question: str, context_docs: List[Dict[str, Any]]) -> str:
        """生成RAG回答"""
        context_parts = []
        for i, doc in enumerate(context_docs, 1):
            source = doc['metadata'].get('source', 'Unknown')
            filename = os.path.basename(source)
            context_parts.append(f"=== 参考文档 {i}: {filename} ===\n{doc['content']}")
        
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

用户问题：{question}

请基于以上文档内容提供专业、全面的回答：
"""
        
        return self._call_deepseek_api(prompt)
    
    def _generate_general_answer(self, question: str) -> str:
        """生成通用回答"""
        prompt = f"""
你是一个友好的AI助手。请回答用户的日常问题。

用户问题：{question}

请以友好、自然的方式回答：
"""
        
        return self._call_deepseek_api(prompt)
    
    def _call_deepseek_api(self, prompt: str) -> str:
        """调用DeepSeek API"""
        try:
            openai.api_key = self.deepseek_api_key
            openai.api_base = self.deepseek_base_url
        
            response = openai.ChatCompletion.create(
            model=self.deepseek_chat_model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=1000,
            temperature=0.1
        )
        
            return response['choices'][0]['message']['content']
        except Exception as e:
            logger.error(f"DeepSeek API调用失败: {e}")
        # 添加详细的错误信息
            logger.error(f"API密钥前10位: {self.deepseek_api_key[:10]}")
            logger.error(f"错误类型: {type(e).__name__}")
        
        # 返回本地回退回答，而不是错误信息
        return "当前AI服务连接异常。作为Vue.js技术专家，我可以告诉您：Vue.js是一个渐进式JavaScript框架，用于构建用户界面。它采用组件化架构，支持响应式数据绑定和虚拟DOM。建议您检查网络连接或API密钥配置。"

# 全局RAG引擎实例
rag_engine = RAGEngine()