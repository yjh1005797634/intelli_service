# """
# Intelli Service 后端启动文件
# 智能客服系统 - 基础对话验证功能
# """

# from fastapi import FastAPI, HTTPException
# from fastapi.middleware.cors import CORSMiddleware
# import time
# import logging
# import asyncio
# import httpx
# import json
# from typing import Optional
# from pydantic import BaseModel, Field, validator

# # 配置日志
# logging.basicConfig(level=logging.INFO)
# logger = logging.getLogger(__name__)

# # 创建FastAPI应用实例
# app = FastAPI(
#     title="Intelli Service",
#     description="智能客服系统后端API",
#     version="1.0.0"
# )

# # CORS中间件配置 - 允许前端跨域请求
# # 这是前后端分离架构的关键配置，允许来自前端服务器的请求
# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["http://localhost:5173"],  # 允许前端开发服务器的源
#     allow_credentials=True,
#     allow_methods=["*"],  # 允许所有HTTP方法
#     allow_headers=["*"],  # 允许所有HTTP头
# )


# @app.get("/")
# async def root():
#     """根路径，返回应用基本信息"""
#     return {
#         "message": "欢迎使用 Intelli Service 智能客服系统",
#         "version": "1.0.0",
#         "docs": "/docs"
#     }


# from pydantic import BaseModel, Field, validator
# import re

# class ChatRequest(BaseModel):
#     message: str = Field(..., min_length=1, max_length=1000)
    
#     @validator('message')
#     def validate_message(cls, v):
#         # 去除首尾空格后检查是否为空
#         if not v.strip():
#             raise ValueError('消息内容不能为空或纯空格')
        
#         # 检查是否包含特殊字符（可选）
#         if re.search(r'[<>{}]', v):
#             raise ValueError('消息包含不允许的特殊字符')
            
#         return v.strip()

# class ChatResponse(BaseModel):
#     message: str
#     status: str = "success"
#     error: Optional[str] = None

# @app.get("/chat")
# async def chat_get():
#     """
#     基础对话验证接口（GET方法）
#     暂时返回固定响应，用于前后端联调测试
#     """
#     return {"message": "Hello from backend!"}



# # DeepSeek API 配置
# DEEPSEEK_API_KEY = "sk-ec470bf77bde4948b0925ad99f031394"  # 请替换为您的DeepSeek API密钥
# DEEPSEEK_API_URL = "https://api.deepseek.com/v1/chat/completions"

# # 调用DeepSeek API
# async def call_deepseek_api(message: str) -> str:
#     """调用DeepSeek API获取AI回复"""
#     logger.info(f"准备调用DeepSeek API，消息: {message}")
    
#     headers = {
#         "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
#         "Content-Type": "application/json"
#     }
    
#     payload = {
#         "model": "deepseek-chat",
#         "messages": [
#             {
#                 "role": "system",
#                 "content": "你是一个专业的智能客服助手，为用户提供友好、准确、有帮助的回答。请用简洁明了的语言回复用户问题。"
#             },
#             {
#                 "role": "user",
#                 "content": message
#             }
#         ],
#         "max_tokens": 1000,
#         "temperature": 0.7,
#         "stream": False
#     }
    
#     try:
#         logger.info("发送请求到DeepSeek API...")
#         async with httpx.AsyncClient(timeout=30.0) as client:
#             response = await client.post(
#                 DEEPSEEK_API_URL,
#                 headers=headers,
#                 json=payload
#             )
            
#             logger.info(f"DeepSeek API响应状态: {response.status_code}")
            
#             if response.status_code == 200:
#                 result = response.json()
#                 logger.info(f"DeepSeek API响应结构: {str(result)[:200]}...")
                
#                 if "choices" in result and len(result["choices"]) > 0:
#                     ai_message = result["choices"][0]["message"]["content"]
#                     logger.info(f"DeepSeek AI回复成功: {ai_message[:100]}...")
#                     return ai_message
#                 else:
#                     logger.error("DeepSeek API响应格式错误：缺少choices字段")
#                     return "抱歉，AI服务响应格式错误。"
#             else:
#                 logger.error(f"DeepSeek API错误: {response.status_code}, {response.text}")
#                 return "抱歉，AI服务暂时不可用，请稍后重试。"
                
#     except httpx.TimeoutException:
#         logger.error("DeepSeek API请求超时")
#         return "抱歉，AI服务响应超时，请稍后重试。"
#     except Exception as e:
#         logger.error(f"DeepSeek API调用失败: {e}")
#         logger.error(f"错误类型: {type(e).__name__}")
#         return "抱歉，AI服务暂时不可用，请稍后重试。"

# @app.post("/chat")
# async def chat_post(request: ChatRequest):
#     """
#     智能客服对话接口（POST方法）
#     接收用户消息，调用DeepSeek API返回AI回复
#     """
#     start_time = time.time()
    
#     try:
#         logger.info(f"收到用户消息: {request.message[:50]}...")
        
#         # 输入验证（Pydantic已经处理，这里做额外检查）
#         if len(request.message) > 800:
#             logger.warning("消息长度超过800字符")
#             return {
#                 "message": "消息过长，请控制在800字符以内",
#                 "status": "error",
#                 "code": "MESSAGE_TOO_LONG"
#             }
        
#         # 调用DeepSeek API
#         logger.info("开始调用DeepSeek API...")
#         ai_response = await call_deepseek_api(request.message)
#         logger.info(f"DeepSeek API返回: {ai_response[:100]}...")
        
#         processing_time = time.time() - start_time
#         logger.info(f"AI回复生成完成，耗时: {processing_time:.2f}秒")
        
#         # 检查是否为DeepSeek真实回复
#         if "我已收到您的消息" in ai_response:
#             logger.warning("检测到固定回复模板，DeepSeek API可能未生效")
#         else:
#             logger.info("确认收到DeepSeek AI真实回复")
        
#         return {
#             "message": ai_response,
#             "status": "success",
#             "processing_time": f"{processing_time:.2f}秒"
#         }
        
#     except Exception as e:
#         logger.error(f"处理消息时发生错误: {e}")
#         logger.error(f"错误类型: {type(e).__name__}")
#         logger.error(f"错误详情: {str(e)}")
#         return {
#             "message": "系统繁忙，请稍后重试",
#             "status": "error",
#             "code": "INTERNAL_ERROR",
#             "suggestion": "请联系技术支持"
#         }

# # 健康检查接口（带详细状态）
# @app.get("/health")
# async def health_check():
#     """健康检查接口，返回详细系统状态"""
#     return {
#         "status": "healthy",
#         "service": "Intelli Service Backend",
#         "timestamp": time.time(),
#         "version": "1.0.0",
#         "features": ["chat", "deepseek_integration", "health_check", "error_handling"]
#     }

# # DeepSeek API测试接口
# @app.get("/test-deepseek")
# async def test_deepseek():
#     """测试DeepSeek API连接"""
#     try:
#         test_message = "你好，请简单介绍一下你自己"
#         response = await call_deepseek_api(test_message)
#         return {
#             "status": "success",
#             "test_message": test_message,
#             "ai_response": response,
#             "message": "DeepSeek API连接正常"
#         }
#     except Exception as e:
#         return {
#             "status": "error",
#             "error": str(e),
#             "message": "DeepSeek API连接失败"
#         }


# @app.get("/health")
# async def health_check():
#     """健康检查接口"""
#     return {"status": "healthy", "service": "Intelli Service Backend"}


# if __name__ == "__main__":
#     import uvicorn
#     # 启动开发服务器
#     uvicorn.run(
#         "app.main:app",
#         host="0.0.0.0",  # 允许所有网络接口访问
#         port=8000,       # 使用8000端口
#         reload=True      # 开发模式，代码变更自动重启
#     )


"""
Intelli Service 后端启动文件
智能客服系统 - 基础对话验证功能
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import time
import logging
import asyncio
import httpx
import json
import os
from typing import Optional
from pydantic import BaseModel, Field
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 创建FastAPI应用实例
app = FastAPI(
    title="Intelli Service",
    description="智能客服系统后端API",
    version="1.0.0"
)

# CORS中间件配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    """根路径，返回应用基本信息"""
    return {
        "message": "欢迎使用 Intelli Service 智能客服系统",
        "version": "1.0.0",
        "docs": "/docs"
    }

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1000)
    
class ChatResponse(BaseModel):
    message: str
    status: str = "success"
    processing_time: Optional[str] = None

@app.get("/chat")
async def chat_get():
    """
    基础对话验证接口（GET方法）
    暂时返回固定响应，用于前后端联调测试
    """
    return {"message": "Hello from backend!"}

# DeepSeek API 配置（使用环境变量）
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")  # ✅ 从环境变量获取
DEEPSEEK_API_URL = "https://api.deepseek.com/chat/completions"  # ✅ 修正API端点

# 调用DeepSeek API
async def call_deepseek_api(message: str) -> str:
    """调用DeepSeek API获取AI回复"""
    if not DEEPSEEK_API_KEY:
        logger.error("DeepSeek API密钥未配置")
        return "抱歉，AI服务配置有误，请联系管理员。"
    
    logger.info(f"准备调用DeepSeek API，消息: {message}")
    
    headers = {
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        "Content-Type": "application/json"
    }
    
    # ✅ 关键修改：更自然的system prompt
    payload = {
        "model": "deepseek-chat",
        "messages": [
            {
                "role": "system",
                "content": """你是智能客服助手，请直接回答用户的问题，不要重复用户的问题。
                
回复要求：
1. 直接回答问题，不要先说"我已收到您的消息"
2. 保持自然对话风格
3. 如果不知道答案，就坦诚说明
4. 不要用机械的固定模板"""
            },
            {
                "role": "user",
                "content": message
            }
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
                logger.info(f"DeepSeek API响应结构: {str(result)[:200]}...")
                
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
        logger.error(f"错误类型: {type(e).__name__}")
        return "抱歉，AI服务暂时不可用，请稍后重试。"

@app.post("/chat")
async def chat_post(request: ChatRequest):
    """
    智能客服对话接口（POST方法）
    接收用户消息，调用DeepSeek API返回AI回复
    """
    start_time = time.time()
    
    try:
        logger.info(f"收到用户消息: {request.message}")
        
        # 调用DeepSeek API
        ai_response = await call_deepseek_api(request.message)
        
        processing_time = time.time() - start_time
        logger.info(f"AI回复生成完成，耗时: {processing_time:.2f}秒")
        
        # ✅ 检查是否为DeepSeek真实回复
        if any(phrase in ai_response for phrase in ["已收到您的消息", "我已收到", "复述您的问题"]):
            logger.warning("检测到固定回复模板，可能system prompt需要调整")
            # 尝试去掉固定前缀
            lines = ai_response.split('\n')
            filtered_lines = [line for line in lines if not any(phrase in line for phrase in ["已收到您的消息", "我已收到"])]
            if filtered_lines:
                ai_response = '\n'.join(filtered_lines).strip()
        
        return ChatResponse(
            message=ai_response,
            status="success",
            processing_time=f"{processing_time:.2f}秒"
        )
        
    except Exception as e:
        logger.error(f"处理消息时发生错误: {e}")
        return {
            "message": "系统繁忙，请稍后重试",
            "status": "error",
            "code": "INTERNAL_ERROR"
        }

# 健康检查接口（已修复重复问题）
@app.get("/health")
async def health_check():
    """健康检查接口，返回详细系统状态"""
    return {
        "status": "healthy",
        "service": "Intelli Service Backend",
        "timestamp": time.time(),
        "version": "1.0.0",
        "features": ["chat", "deepseek_integration", "health_check", "error_handling"]
    }

# DeepSeek API测试接口
@app.get("/test-deepseek")
async def test_deepseek():
    """测试DeepSeek API连接"""
    try:
        test_message = "你好，请用简单的话介绍一下你自己"
        response = await call_deepseek_api(test_message)
        return {
            "status": "success",
            "test_message": test_message,
            "ai_response": response,
            "message": "DeepSeek API连接正常"
        }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "message": "DeepSeek API连接失败"
        }

if __name__ == "__main__":
    import uvicorn
    # 启动开发服务器
    uvicorn.run(
        app,  # 直接使用app实例
        host="0.0.0.0",
        port=8000,
        reload=True
    )