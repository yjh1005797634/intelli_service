<template>
  <div class="chat-container">
    <!-- 顶部状态栏 -->
    <div class="status-bar">
      <div class="status-content">
        <span class="status-title">智能客服</span>
        <div class="status-indicator">
          <span class="status-dot"></span>
          <span class="status-text">在线</span>
        </div>
      </div>
    </div>

    <!-- 消息显示区域 -->
    <div class="message-area">
      <!-- 去掉el-card的直接包装，使用div替代 -->
      <div class="message-content" ref="messageContainer">
        <!-- 初始显示欢迎语 -->
        <div v-if="messages.length === 0" class="welcome-message">
          <div class="assistant-message">
            <el-avatar :size="32" :src="assistantAvatar" class="avatar">
              <span style="font-size: 16px;">🤖</span>
            </el-avatar>
            <div class="message-bubble assistant-bubble">
              <div class="message-text">您好！我是您的AI助手，随时为您解答问题。</div>
              <div class="message-time">{{ currentTime }}</div>
            </div>
          </div>
        </div>
        
        <!-- 消息列表 -->
        <div v-else class="messages-list">
          <div 
            v-for="(message, index) in messages" 
            :key="index"
            :class="['message-item', message.type]"
          >
            <!-- 客服消息（靠左显示） -->
            <div v-if="message.type === 'assistant'" class="message-left">
              <el-avatar :size="32" :src="message.avatar" class="avatar">
                <span style="font-size: 16px;">🤖</span>
              </el-avatar>
              <div class="message-bubble assistant-bubble">
                <div class="message-text">{{ message.content }}</div>
                <div class="message-time">{{ message.time }}</div>
              </div>
            </div>
            
            <!-- 用户消息（靠右显示） -->
            <div v-else class="message-right">
              <div class="message-bubble user-bubble">
                <div class="message-text">{{ message.content }}</div>
                <div class="message-time">{{ message.time }}</div>
              </div>
              <el-avatar :size="32" :src="message.avatar" class="avatar">
                <span style="font-size: 16px;">👤</span>
              </el-avatar>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 输入区域 -->
    <div class="input-area">
      <el-input
        v-model="inputText"
        placeholder="请输入您的问题..."
        size="large"
        clearable
        @keyup.enter="sendMessage"
      >
        <template #append>
          <el-button 
            type="primary" 
            size="large"
            @click="sendMessage"
            :disabled="!inputText.trim()"
          >
            发送
          </el-button>
        </template>
      </el-input>
    </div>
  </div>
</template>


<script setup>
import { ref, nextTick, onMounted, computed } from 'vue'
import axios from 'axios'  // ✅ 关键：添加axios导入

// 响应式数据
const inputText = ref('')
const messages = ref([])
const messageContainer = ref(null)
const assistantAvatar = 'https://api.dicebear.com/7.x/bottts/svg?seed=assistant'

// 当前时间
const currentTime = computed(() => {
  const now = new Date()
  return `${now.getHours().toString().padStart(2, '0')}:${now.getMinutes().toString().padStart(2, '0')}`
})

// 格式化时间
const formatTime = () => {
  const now = new Date()
  return `${now.getHours().toString().padStart(2, '0')}:${now.getMinutes().toString().padStart(2, '0')}`
}

// 发送消息函数 - 已修复
const sendMessage = async () => {
  if (!inputText.value.trim()) return
  
  const userMessage = inputText.value.trim()
  
  // 添加用户消息
  messages.value.push({
    type: 'user',
    content: userMessage,
    time: formatTime(),
    avatar: 'https://api.dicebear.com/7.x/avataaars/svg?seed=user'
  })
  
  // 清空输入框
  inputText.value = ''
  
  // 滚动到底部
  scrollToBottom()
  
  try {
    // ✅ 调用真实后端API
    const response = await axios.post('http://localhost:8000/chat', {
      message: userMessage
    })
    
    // 添加AI回复
    messages.value.push({
      type: 'assistant',
      content: response.data.message,  // 使用DeepSeek的真实回复
      time: formatTime(),
      avatar: assistantAvatar
    })
    
  } catch (error) {
    console.error('请求失败:', error)
    
    // 错误处理
    messages.value.push({
      type: 'assistant',
      content: '抱歉，服务暂时不可用，请稍后重试。',
      time: formatTime(),
      avatar: assistantAvatar
    })
  }
  
  // 滚动到底部
  scrollToBottom()
}

// 滚动到底部函数
const scrollToBottom = () => {
  nextTick(() => {
    if (messageContainer.value) {
      messageContainer.value.scrollTop = messageContainer.value.scrollHeight
    }
  })
}

// 组件挂载后滚动到底部
onMounted(() => {
  scrollToBottom()
})
</script>



<style scoped>
/* === 核心修复：确保flex布局正常工作 === */
.chat-container {
  max-width: 800px;
  margin: 0 auto;
  padding: 0;  /* 关键修改：移除padding，让子元素控制 */
  height: 100vh;
  display: flex;
  flex-direction: column;
  background: #f5f7fa;
  overflow: hidden;  /* 防止整个容器滚动 */
}

/* === 1. 顶部状态栏固定 === */
.status-bar {
  background: white;
  padding: 12px 20px;
  border-radius: 0;  /* 关键：去掉圆角 */
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
  margin-bottom: 8px;
  position: sticky;  /* 关键：粘性定位 */
  top: 0;            /* 关键：固定在顶部 */
  z-index: 1000;     /* 关键：确保在最上层 */
  flex-shrink: 0;    /* 关键：不收缩 */
}

/* === 2. 消息区域可滚动 === */
.message-area {
  flex: 1;           /* 关键：占据剩余所有空间 */
  margin-bottom: 12px;
  min-height: 0;     /* 关键：允许收缩 */
  display: flex;     /* 关键：flex容器 */
  flex-direction: column;
}

.message-card {
  height: 100%;      /* 关键：占满父容器 */
  background: white;
  border-radius: 0;  /* 关键：去掉圆角 */
  display: flex;
  flex-direction: column;
}

.message-content {
  flex: 1;           /* 关键：占满card的剩余空间 */
  overflow-y: auto;  /* 关键：垂直滚动 */
  padding: 16px;
  min-height: 0;     /* 关键：允许收缩 */
}

/* === 3. 底部输入框固定 === */
.input-area {
  background: white;
  padding: 16px;
  border-radius: 0;  /* 关键：去掉圆角 */
  box-shadow: 0 -2px 8px rgba(0, 0, 0, 0.1);  /* 关键：顶部阴影 */
  position: sticky;  /* 关键：粘性定位 */
  bottom: 0;         /* 关键：固定在底部 */
  z-index: 1000;     /* 关键：确保在最上层 */
  flex-shrink: 0;    /* 关键：不收缩 */
}

/* === 以下是你原有的样式，保持不变或微调 === */

.status-content {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.status-title {
  font-size: 16px;
  font-weight: 600;
  color: #333;
}

.status-indicator {
  display: flex;
  align-items: center;
  gap: 6px;
}

.status-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #52c41a;
  animation: pulse 2s infinite;
}

.status-text {
  font-size: 12px;
  color: #52c41a;
}

@keyframes pulse {
  0% { opacity: 1; }
  50% { opacity: 0.5; }
  100% { opacity: 1; }
}

/* 欢迎消息样式 */
.welcome-message {
  margin-bottom: 16px;
}

.assistant-message {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  max-width: 70%;
}

.empty-message {
  display: flex;
  align-items: flex-start;
  justify-content: center;
  padding-top: 20px;
}

.messages-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.message-item {
  display: flex;
}

/* 客服消息样式（靠左自适应） */
.message-left {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  justify-content: flex-start;
  width: 100%;
}

/* 用户消息样式（靠右自适应） */
.message-right {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  justify-content: flex-end;
  width: 100%;
}

.avatar {
  flex-shrink: 0;
}

/* 用户消息头像固定在右侧 */
.message-right .avatar {
  order: 2;
}

/* 用户消息气泡在左侧 */
.message-right .user-bubble {
  order: 1;
}

.message-bubble {
  position: relative;
  padding: 8px 12px;
  border-radius: 12px;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.05);
  min-width: 80px;
  max-width: 70%;
  word-wrap: break-word;
  line-height: 1.5;
  width: fit-content;
  max-width: 70%;
}

/* 客服消息气泡（渐变背景：浅绿色） */
.assistant-bubble {
  background: linear-gradient(135deg, #f0f9eb 0%, #e6f7e6 100%);
  border-bottom-left-radius: 8px;
  border: 1px solid #d9f7be;
}

/* 用户消息气泡（渐变背景：浅蓝色） */
.user-bubble {
  background: linear-gradient(135deg, #e6f7ff 0%, #d4eeff 100%);
  border-bottom-right-radius: 8px;
  border: 1px solid #91d5ff;
}

.message-text {
  font-size: 14px;
  color: #333;
  line-height: 1.5;
  margin-bottom: 16px;
  white-space: pre-wrap;
  word-break: break-word;
}

.message-time {
  position: absolute;
  font-size: 11px;
  color: #888;
  bottom: 2px;
}

/* 用户消息时间戳：右下角 */
.user-bubble .message-time {
  right: 4px;
}

/* 客服消息时间戳：左下角 */
.assistant-bubble .message-time {
  left: 4px;
}

/* 滚动条样式 */
.message-content::-webkit-scrollbar {
  width: 6px;
}

.message-content::-webkit-scrollbar-track {
  background: #f1f1f1;
  border-radius: 3px;
}

.message-content::-webkit-scrollbar-thumb {
  background: #c1c1c1;
  border-radius: 3px;
}

.message-content::-webkit-scrollbar-thumb:hover {
  background: #a8a8a8;
}

/* === 移动端适配 - 修改高度计算 === */
@media (max-width: 768px) {
  .chat-container {
    padding: 0;  /* 关键：移动端也去掉padding */
    height: 100vh;
    max-width: 100%;
  }
  
  .status-bar {
    padding: 10px 12px;
    border-radius: 0;  /* 关键：去掉圆角 */
    margin-bottom: 6px;
  }
  
  .message-content {
    height: auto;  /* 关键：改为auto，flex布局控制 */
    padding: 10px;
  }
  
  /* 其他移动端样式保持不变... */
}

/* === 关键：为Element Plus输入框添加样式 === */
:deep(.el-input) {
  border-radius: 8px;
}

:deep(.el-input__inner) {
  border-radius: 8px;
}

:deep(.el-button) {
  border-radius: 8px;
}
</style>