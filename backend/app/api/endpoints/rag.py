"""
RAG API端点 - 支持Vue.js技术问答
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, List
import logging

from app.core.rag_engine import rag_engine

# 配置日志
logger = logging.getLogger(__name__)

router = APIRouter()

class RAGQueryRequest(BaseModel):
    """RAG查询请求模型"""
    question: str = Field(..., min_length=1, max_length=1000, description="用户问题")
    mode: str = Field(default="rag", description="查询模式: rag(技术问答)或normal(普通聊天)")

class RAGQueryResponse(BaseModel):
    """RAG查询响应模型"""
    answer: str = Field(..., description="AI回答")
    references: List[str] = Field(default=[], description="参考文档列表")
    mode: str = Field(..., description="查询模式")
    processing_time: str = Field(..., description="处理时间")
    success: bool = Field(..., description="是否成功")
    error: Optional[str] = Field(default=None, description="错误信息")

@router.post("/query", response_model=RAGQueryResponse)
async def rag_query(request: RAGQueryRequest):
    """
    RAG技术问答接口
    
    支持两种模式：
    - rag: 基于Vue.js文档的技术问答
    - normal: 普通聊天模式
    """
    try:
        logger.info(f"收到RAG查询请求: 模式={request.mode}, 问题={request.question[:50]}...")
        
        # 输入验证
        if not request.question.strip():
            raise HTTPException(status_code=400, detail="问题内容不能为空")
        
        if request.mode not in ["rag", "normal"]:
            raise HTTPException(status_code=400, detail="模式必须是'rag'或'normal'")
        
        # 调用RAG引擎
        result = rag_engine.query(request.question, request.mode)
        
        logger.info(f"RAG查询完成: 模式={result['mode']}, 耗时={result['processing_time']}")
        
        return RAGQueryResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"RAG查询处理失败: {e}")
        raise HTTPException(status_code=500, detail=f"系统处理失败: {str(e)}")

@router.get("/status")
async def rag_status():
    """RAG系统状态检查"""
    return {
        "status": "active",
        "documents_loaded": len(rag_engine.texts),
        "cache_size": len(rag_engine.query_cache),
        "engine_initialized": True
    }