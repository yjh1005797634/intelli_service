<script setup>
import { RouterView } from 'vue-router'
</script>

<template>
  <div id="app">
    <!-- 简洁的顶部导航栏 -->
    <header class="app-header">
      <div class="header-content">
        <h1 class="logo">Intelli Service</h1>
        <span class="tagline">智能客服系统</span>
      </div>
    </header>
    
    <!-- 主内容区域 -->
    <main class="app-main">
      <RouterView />
    </main>
  </div>
</template>

<style scoped>
#app {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.app-header {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  padding: 1rem 2rem;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
}

.header-content {
  max-width: 1200px;
  margin: 0 auto;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.logo {
  font-size: 1.8rem;
  font-weight: bold;
  margin: 0;
}

.tagline {
  font-size: 1rem;
  opacity: 0.9;
}

.app-main {
  flex: 1;
  background: #f5f5f5;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .app-header {
    padding: 1rem;
  }
  
  .header-content {
    flex-direction: column;
    gap: 0.5rem;
    text-align: center;
  }
  
  .logo {
    font-size: 1.5rem;
  }
}
</style>