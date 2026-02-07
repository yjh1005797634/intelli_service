"""
Intelli Service 后端启动文件 - 修复流式输出版本
智能客服系统 - 集成RAG技术问答功能 + 流式输出
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
import time
import logging
import asyncio
import httpx
import json
import os
import re
from typing import Optional, List, AsyncGenerator
from pydantic import BaseModel, Field, validator
from dotenv import load_dotenv

# ====================== 配置区域 ======================
# 1. 首先加载环境变量
load_dotenv()

# 2. 配置日志（必须在其他操作之前）
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 3. 然后导入RAG引擎
try:
    from app.core.rag_engine import rag_engine
    RAG_ENGINE_AVAILABLE = True
    logger.info("✅ RAG引擎导入成功")
except ImportError as e:
    logger.warning(f"⚠️  RAG引擎导入失败: {e}")
    RAG_ENGINE_AVAILABLE = False
    # 创建占位对象
    rag_engine = None

# ====================== 创建FastAPI应用实例 ======================
app = FastAPI(
    title="Intelli Service",
    description="智能客服系统后端API - 集成RAG技术问答 + 流式输出",
    version="1.2.0"
)

# ====================== CORS中间件配置 ======================
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Vue前端地址
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ====================== 数据模型 ======================
class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1000)
    mode: str = Field(default="rag", description="聊天模式: normal(普通)或rag(技术问答)")
    
    @validator('message')
    def validate_message(cls, v):
        if not v.strip():
            raise ValueError('消息内容不能为空或纯空格')
        if re.search(r'[<>{}]', v):
            raise ValueError('消息包含不允许的特殊字符')
        return v.strip()
    
    @validator('mode')
    def validate_mode(cls, v):
        if v not in ["normal", "rag"]:
            raise ValueError('模式必须是normal或rag')
        return v

class ChatResponse(BaseModel):
    message: str
    references: List[str] = []
    mode: str = "normal"
    status: str = "success"
    processing_time: Optional[str] = None
    error: Optional[str] = None

# ====================== 全局配置 ======================
# DeepSeek API 配置
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
DEEPSEEK_API_URL = "https://api.deepseek.com/v1/chat/completions"

# 检查API密钥
if not DEEPSEEK_API_KEY:
    logger.warning("⚠️  DeepSeek API密钥未配置！请设置DEEPSEEK_API_KEY环境变量")

# ====================== 非流式API调用 ======================
async def call_deepseek_api(message: str, system_prompt: str = None) -> str:
    """调用DeepSeek API获取AI回复（非流式）"""
    if not DEEPSEEK_API_KEY:
        logger.error("DeepSeek API密钥未配置")
        return "抱歉，AI服务配置有误，请联系管理员。"
    
    logger.info(f"调用DeepSeek API，消息: {message[:50]}...")
    
    headers = {
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        "Content-Type": "application/json"
    }
    
    # 默认系统提示词
    if not system_prompt:
        system_prompt = """你是一个专业的智能客服助手，为用户提供友好、准确、有帮助的回答。请用简洁明了的语言回复用户问题。"""
    
    payload = {
        "model": "deepseek-chat",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": message}
        ],
        "max_tokens": 1000,
        "temperature": 0.7,
        "stream": False
    }
    
    try:
        logger.info("发送请求到DeepSeek API...")
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                DEEPSEEK_API_URL,
                headers=headers,
                json=payload
            )
            
            logger.info(f"DeepSeek API响应状态: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                
                if "choices" in result and len(result["choices"]) > 0:
                    ai_message = result["choices"][0]["message"]["content"]
                    logger.info(f"DeepSeek AI回复成功: {ai_message[:100]}...")
                    return ai_message
                else:
                    logger.error("DeepSeek API响应格式错误：缺少choices字段")
                    return "抱歉，AI服务响应格式错误。"
            else:
                logger.error(f"DeepSeek API错误: {response.status_code}, {response.text}")
                return f"抱歉，AI服务暂时不可用，错误代码: {response.status_code}"
                
    except httpx.TimeoutException:
        logger.error("DeepSeek API请求超时")
        return "抱歉，AI服务响应超时，请稍后重试。"
    except Exception as e:
        logger.error(f"DeepSeek API调用失败: {e}")
        return "抱歉，AI服务暂时不可用，请稍后重试。"

# ====================== 流式API调用 ======================
async def call_deepseek_api_stream(message: str, system_prompt: str = None) -> AsyncGenerator[str, None]:
    """调用DeepSeek API获取流式回复"""
    if not DEEPSEEK_API_KEY:
        yield "错误：API密钥未配置"
        return
    
    logger.info(f"调用DeepSeek流式API，消息: {message[:50]}...")
    
    headers = {
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        "Content-Type": "application/json",
        "Accept": "text/event-stream"
    }
    
    # 默认系统提示词
    if not system_prompt:
        system_prompt = "你是一个专业的智能客服助手。"
    
    payload = {
        "model": "deepseek-chat",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": message}
        ],
        "max_tokens": 1000,
        "temperature": 0.7,
        "stream": True  # 关键：启用流式
    }
    
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            async with client.stream(
                "POST",
                DEEPSEEK_API_URL,
                headers=headers,
                json=payload
            ) as response:
                
                if response.status_code == 200:
                    async for line in response.aiter_lines():
                        if line.startswith("data: "):
                            data_line = line[6:]  # 去掉"data: "前缀
                            
                            if data_line == "[DONE]":
                                break
                            
                            try:
                                data = json.loads(data_line)
                                if "choices" in data and len(data["choices"]) > 0:
                                    delta = data["choices"][0].get("delta", {})
                                    if "content" in delta:
                                        content = delta["content"]
                                        yield content
                            except json.JSONDecodeError:
                                logger.warning(f"无法解析流数据: {data_line}")
                else:
                    error_text = await response.aread()
                    logger.error(f"流式API错误: {response.status_code}, {error_text}")
                    yield f"抱歉，AI服务错误: {response.status_code}"
                    
    except httpx.TimeoutException:
        logger.error("流式API请求超时")
        yield "抱歉，AI服务响应超时，请稍后重试。"
    except Exception as e:
        logger.error(f"流式API调用失败: {e}")
        yield "抱歉，AI服务暂时不可用，请稍后重试。"

# ====================== 流式响应生成器 ======================
async def generate_stream_response(text: str, speed: float = 0.02) -> AsyncGenerator[str, None]:
    """将文本转换为流式响应（模拟打字机效果）"""
    for char in text:
        yield char
        await asyncio.sleep(speed)

async def generate_rag_stream_response(question: str) -> AsyncGenerator[str, None]:
    """生成RAG流式响应"""
    if not RAG_ENGINE_AVAILABLE or rag_engine is None:
        yield "错误：RAG引擎不可用"
        return
    
    try:
        # 1. 判断是否Vue问题
        is_vue_question = False
        try:
            is_vue_question = rag_engine._is_vue_related_question(question)
        except:
            # 如果RAG引擎没有这个方法，使用简单判断
            vue_keywords = ["vue", "组件", "响应式", "composition", "选项式", "路由"]
            is_vue_question = any(keyword in question.lower() for keyword in vue_keywords)
        
        logger.info(f"问题判断: '{question}' -> Vue问题? {is_vue_question}")
        
        # 2. 如果不是Vue问题，返回限制性回复
        if not is_vue_question:
            restriction_msg = "您有关于Vue.js的问题，我很乐意为您解答。对于其他类型的问题，建议您咨询相关领域的专家或查阅官方文档。"
            async for char in generate_stream_response(restriction_msg):
                yield char
            return
        
        # 3. 检索相关文档
        relevant_docs = []
        try:
            relevant_docs = rag_engine._search_relevant_documents(question)
        except Exception as e:
            logger.error(f"文档检索失败: {e}")
            yield "抱歉，知识库检索失败。"
            return
        
        logger.info(f"检索到 {len(relevant_docs)} 个相关文档")
        
        # 4. 如果没有相关文档
        if not relevant_docs:
            no_docs_msg = "抱歉，这个问题超出了当前Vue.js知识库的范围。建议您查阅Vue.js官方文档或提出更具体的技术问题。"
            async for char in generate_stream_response(no_docs_msg):
                yield char
            return
        
        # 5. 构建RAG提示词
        context_parts = []
        for i, doc in enumerate(relevant_docs[:3]):  # 最多使用3个文档
            source = doc.get('metadata', {}).get('source', 'Unknown')
            filename = os.path.basename(source) if source != 'Unknown' else f"文档{i+1}"
            content = doc.get('content', '')
            context_parts.append(f"【{filename}】\n{content}")
        
        context = "\n\n".join(context_parts)
        
        system_prompt = f"""你是一个专业的Vue.js技术专家，请基于以下文档内容回答问题。

要求：
1. 如果文档中有相关信息，请基于文档内容提供详细、准确的回答
2. 如果文档中没有相关信息，请明确说明"根据文档无法回答"
3. 回答要专业、有条理，包含具体的示例和代码片段
4. 不要编造文档中没有的信息

相关文档内容：
{context}

请基于以上文档回答以下问题："""
        
        # 6. 调用流式API
        full_prompt = f"{system_prompt}\n\n问题：{question}\n\n回答："
        
        async for chunk in call_deepseek_api_stream(full_prompt, "你是一个Vue.js技术专家"):
            yield chunk
            
    except Exception as e:
        logger.error(f"RAG流式响应生成失败: {e}")
        yield "抱歉，AI服务暂时不可用，请稍后重试。"

# ====================== API路由 ======================
@app.get("/")
async def root():
    """根路径，返回应用基本信息"""
    return {
        "message": "欢迎使用 Intelli Service 智能客服系统",
        "version": "1.2.0",
        "features": ["基础聊天", "RAG技术问答", "流式输出", "Vue.js知识库"],
        "endpoints": {
            "普通聊天": "POST /api/chat",
            "流式聊天": "POST /api/chat/stream",
            "健康检查": "GET /health",
            "API文档": "/docs"
        }
    }

@app.get("/chat")
async def chat_get():
    """基础对话验证接口（GET方法）"""
    return {"message": "Intelli Service 智能客服系统已就绪"}

@app.post("/chat", response_model=ChatResponse)
async def chat_post(request: ChatRequest):
    """
    智能客服对话接口（POST方法）- 非流式
    支持两种模式：普通聊天和技术问答（RAG）
    """
    start_time = time.time()
    
    try:
        logger.info(f"非流式请求: 模式={request.mode}, 消息={request.message[:50]}...")
        
        # 输入验证
        if len(request.message) > 800:
            return ChatResponse(
                message="消息过长，请控制在800字符以内",
                status="error",
                error="MESSAGE_TOO_LONG"
            )
        
        if request.mode == "rag":
            # RAG技术问答模式
            if not RAG_ENGINE_AVAILABLE or rag_engine is None:
                return ChatResponse(
                    message="RAG引擎不可用，请使用普通聊天模式",
                    status="error"
                )
            
            try:
                rag_result = rag_engine.query(request.message, "rag")
                processing_time = time.time() - start_time
                
                return ChatResponse(
                    message=rag_result.get("answer", "未获取到回答"),
                    references=rag_result.get("references", []),
                    mode="rag",
                    status="success" if rag_result.get("success") else "error",
                    processing_time=f"{processing_time:.2f}秒"
                )
            except Exception as e:
                logger.error(f"RAG查询失败: {e}")
                return ChatResponse(
                    message="RAG查询失败，请稍后重试",
                    status="error"
                )
        else:
            # 普通聊天模式
            system_prompt = """你是一个智能客服助手，请直接、友好地回答用户问题。"""
            ai_response = await call_deepseek_api(request.message, system_prompt)
            
            processing_time = time.time() - start_time
            
            return ChatResponse(
                message=ai_response,
                mode="normal",
                status="success",
                processing_time=f"{processing_time:.2f}秒"
            )
        
    except Exception as e:
        logger.error(f"处理消息时发生错误: {e}")
        return ChatResponse(
            message="系统繁忙，请稍后重试",
            status="error",
            error="INTERNAL_ERROR"
        )

@app.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    """
    流式聊天接口（POST方法）
    支持实时逐字输出，提升用户体验
    """
    logger.info(f"流式请求: 模式={request.mode}, 消息={request.message[:50]}...")
    
    # 输入验证
    if len(request.message) > 800:
        async def error_stream():
            yield "消息过长，请控制在800字符以内"
        
        return StreamingResponse(
            error_stream(),
            media_type="text/plain"
        )
    
    if request.mode == "rag":
        # RAG技术问答模式（流式）
        return StreamingResponse(
            generate_rag_stream_response(request.message),
            media_type="text/plain",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no"  # 禁用Nginx缓冲
            }
        )
    else:
        # 普通聊天模式（流式）
        system_prompt = "你是一个智能客服助手，请直接、友好地回答用户问题。"
        
        async def normal_stream():
            async for chunk in call_deepseek_api_stream(request.message, system_prompt):
                yield chunk
        
        return StreamingResponse(
            normal_stream(),
            media_type="text/plain",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no"
            }
        )

# ====================== 工具接口 ======================
@app.get("/health")
async def health_check():
    """健康检查接口，返回详细系统状态"""
    rag_status = {
        "available": RAG_ENGINE_AVAILABLE,
        "message": "RAG引擎正常" if RAG_ENGINE_AVAILABLE else "RAG引擎不可用"
    }
    
    if RAG_ENGINE_AVAILABLE and rag_engine is not None:
        try:
            # 尝试获取RAG引擎状态
            if hasattr(rag_engine, 'texts'):
                rag_status["documents_loaded"] = len(rag_engine.texts)
            rag_status["engine_ready"] = True
        except:
            rag_status["details"] = "无法获取RAG引擎详情"
    
    return {
        "status": "healthy",
        "service": "Intelli Service",
        "version": "1.2.0",
        "rag_status": rag_status,
        "deepseek_api": "已配置" if DEEPSEEK_API_KEY else "未配置",
        "timestamp": time.time(),
        "features": ["chat", "chat/stream", "rag", "health"]
    }

@app.get("/test-deepseek")
async def test_deepseek():
    """测试DeepSeek API连接"""
    try:
        test_message = "你好，请简单介绍一下你自己"
        response = await call_deepseek_api(test_message)
        return {
            "status": "success",
            "test_message": test_message,
            "ai_response": response[:200] + "..." if len(response) > 200 else response,
            "message": "DeepSeek API连接正常"
        }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "message": "DeepSeek API连接失败"
        }

@app.get("/test-stream")
async def test_stream():
    """测试流式接口"""
    async def test_stream_generator():
        test_text = "这是一个流式响应测试。"
        test_text += "\n流式输出可以逐字显示内容。"
        test_text += "\n这样用户可以看到AI的思考过程。"
        
        for line in test_text.split("\n"):
            for char in line:
                yield char
                await asyncio.sleep(0.05)
            yield "\n"
            await asyncio.sleep(0.1)
    
    return StreamingResponse(
        test_stream_generator(),
        media_type="text/plain"
    )

# ====================== 应用启动 ======================
@app.on_event("startup")
async def startup_event():
    """应用启动时执行"""
    logger.info("🚀 Intelli Service 后端服务启动中...")
    
    # 检查环境配置
    if not DEEPSEEK_API_KEY:
        logger.warning("⚠️  警告：DEEPSEEK_API_KEY环境变量未设置！")
    
        if RAG_ENGINE_AVAILABLE and rag_engine is not None:
        # RAG引擎已经在导入时初始化，这里只记录状态
            logger.info("✅ RAG引擎已就绪")
        # 可以尝试检查一些属性，但不要调用initialize
        try:
            # 如果有texts属性，可以显示加载的文档片段数量
            if hasattr(rag_engine, 'texts'):
                logger.info(f"   文档片段数量: {len(rag_engine.texts)}")
        except Exception as e:
            logger.error(f"❌ 获取RAG引擎状态失败: {e}")
    else:
        logger.warning("⚠️  RAG引擎不可用，RAG功能将受限")
    
    logger.info("✅ Intelli Service 后端服务启动完成")

if __name__ == "__main__":
    import uvicorn
    
    # 启动开发服务器
    uvicorn.run(
        "app.main:app",  # 注意：这里应该是模块路径
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )