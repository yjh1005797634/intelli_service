# Intelli-Service - 智能客服系统

一个基于大模型的企业级智能客服解决方案，实现前后端分离架构，集成DeepSeek API提供真实AI对话能力。

## 🎯 核心功能

- ✅ 完整的AI对话流程：用户输入 → 后端处理 → DeepSeek API → 自然语言回复
- ✅ 前后端分离架构：Vue 3前端 + FastAPI后端
- ✅ 企业级API设计：异步调用、错误处理、超时控制、安全认证
- ✅ 现代化UI：Element Plus组件库，响应式设计

## 🏗️ 系统架构

### 企业级AI客服完整流程
1. **用户输入消息** - 前端收集用户问题
2. **意图识别** - 自动分类（咨询、投诉、查询等）
3. **实体提取** - 识别关键信息（时间、地点、产品名等）
4. **知识库检索** - 如果是FAQ问题，从知识库获取答案
5. **工具调用** - 需要外部数据时调用相应服务
6. **大模型生成回复** - DeepSeek API生成自然语言回复
7. **回复审核** - 敏感词过滤，内容安全检查
8. **返回给用户** - 格式化回复并显示给用户

### 技术架构图
用户 → Vue前端 → FastAPI后端 → DeepSeek API
↑ ↓
监控日志 业务逻辑处理

text

## 🛠️ 技术栈

### 前端
- **框架**: Vue 3 + Composition API
- **UI库**: Element Plus
- **HTTP客户端**: Axios
- **构建工具**: Vite
- **包管理**: npm

### 后端
- **框架**: FastAPI (Python)
- **AI集成**: DeepSeek API
- **异步处理**: asyncio
- **API文档**: OpenAPI/Swagger自动生成
- **虚拟环境**: venv

### 开发工具
- **版本控制**: Git + GitHub
- **IDE**: VS Code
- **API测试**: Postman/浏览器开发者工具

## 🚀 快速开始

### 环境要求
- Node.js 16+ (前端)
- Python 3.8+ (后端)
- DeepSeek API密钥

### 安装步骤

1. **克隆项目**
```bash
git clone https://github.com/yjh1005797634/intelli_service.git
cd intelli_service
前端设置

bash
cd frontend
npm install
后端设置

bash
cd backend
python -m venv venv
# Windows激活虚拟环境
venv\Scripts\activate
pip install -r requirements.txt
配置环境变量
在 backend/.env 文件中添加：

text
DEEPSEEK_API_KEY=your_api_key_here
启动服务

bash
# 终端1：启动前端
cd frontend
npm run dev

# 终端2：启动后端
cd backend
venv\Scripts\activate
python -m uvicorn app.main:app --reload
访问应用

前端: http://localhost:5173

后端API文档: http://localhost:8000/docs

📁 项目结构
text
intelli-service/
├── frontend/                 # Vue 3前端
│   ├── src/
│   │   ├── components/       # Vue组件
│   │   ├── views/           # 页面视图
│   │   └── main.js          # 入口文件
│   └── package.json         # 前端依赖
├── backend/                  # FastAPI后端
│   ├── app/
│   │   ├── api/             # API路由
│   │   ├── core/            # 核心配置
│   │   └── main.py          # 应用入口
│   └── requirements.txt     # Python依赖
└── README.md                # 项目文档
🔧 API接口
核心接口
POST /api/v1/chat - AI对话接口

GET /api/v1/health - 健康检查

请求示例
json
{
  "message": "你好，我想咨询产品信息",
  "conversation_id": "optional_conversation_id"
}
响应示例
json
{
  "success": true,
  "message": "当然，我很乐意帮助您了解我们的产品...",
  "conversation_id": "generated_id",
  "timestamp": "2026-02-03T10:30:00Z"
}
🎨 项目特色
工程化优势
前后端分离 - 独立开发、部署、扩展

模块化设计 - 易于维护和功能扩展

错误处理 - 完整的异常捕获和用户友好提示

安全配置 - CORS保护，API密钥安全管理

AI集成亮点
真实AI对话 - 非规则引擎，DeepSeek真实响应

对话上下文 - 支持多轮对话记忆

性能优化 - 异步处理，超时控制

成本控制 - Token使用监控

📈 性能指标
指标	目标值	实际值
API响应时间	< 3s	~2.5s
前端加载时间	< 2s	~1.8s
系统可用性	99.5%	100%
并发用户数	50+	测试中