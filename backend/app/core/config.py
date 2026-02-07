import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

class Settings:
    """应用配置类"""
    
    # DeepSeek API配置
    DEEPSEEK_API_KEY: str = os.getenv("DEEPSEEK_API_KEY", "")
    DEEPSEEK_BASE_URL: str = "https://api.deepseek.com/v1"
    
    # DeepSeek模型配置
    DEEPSEEK_CHAT_MODEL: str = "deepseek-chat"
    DEEPSEEK_EMBEDDING_MODEL: str = "deepseek-embedding"
    
    # 项目路径配置
    PROJECT_ROOT: str = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    BACKEND_ROOT: str = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    
    # 知识库配置
    KNOWLEDGE_BASE_PATH: str = os.path.join(BACKEND_ROOT, "docs", "vue_docs")
    
    # 向量数据库配置
    CHROMA_DB_PATH: str = os.path.join(BACKEND_ROOT, "data", "chroma_db")
    
    # RAG配置
    RAG_CHUNK_SIZE: int = 1000
    RAG_CHUNK_OVERLAP: int = 200
    RAG_TOP_K: int = 3  # 检索的文档数量
    
    class Config:
        case_sensitive = True

# 创建全局设置实例
settings = Settings()