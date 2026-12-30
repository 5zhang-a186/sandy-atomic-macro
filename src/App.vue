<script setup>
/**
 * App.vue —— 应用根组件
 *
 * 布局：左侧边栏（会话历史） + 中间聊天区 + 右侧设置抽屉
 *
 * 模型 / 智能体选择已从侧边栏移至设置面板（SettingsPanel）。
 * 会话历史在侧边栏展示，支持新建 / 切换 / 删除，持久化到 localStorage。
 */
import { ref } from 'vue'
import Sidebar from './components/Sidebar.vue'
import ChatArea from './components/ChatArea.vue'
import { useChat } from './composables/useChat.js'

const {
  // 消息与状态
  messages, isThinking, thinkingSteps, activeStepIndex,
  currentStreamingCode, currentStreamingText, streamingMessageId,
  currentThinkingText,
  backendOnline, hasMessages,
  // 会话历史
  conversations, currentConversationId,
  newConversation, switchConversation, deleteConversation,
  // 操作
  sendMessage, continueWithParams, clearMessages, copyCode,
} = useChat()

const sidebarCollapsed = ref(false)

function toggleSidebar() {
  sidebarCollapsed.value = !sidebarCollapsed.value
}
</script>

<template>
  <div class="app-container">
    <!-- 左侧边栏：会话历史 -->
    <Sidebar
      :collapsed="sidebarCollapsed"
      :conversations="conversations"
      :current-conversation-id="currentConversationId"
      :backend-online="backendOnline"
      @toggle-sidebar="toggleSidebar"
      @new-conversation="newConversation"
      @switch-conversation="switchConversation"
      @delete-conversation="deleteConversation"
    />

    <!-- 主聊天区域 -->
    <ChatArea
      :messages="messages"
      :is-thinking="isThinking"
      :thinking-steps="thinkingSteps"
      :active-step-index="activeStepIndex"
      :streaming-message-id="streamingMessageId"
      :has-messages="hasMessages"
      :thinking-text="currentThinkingText"
      @send="sendMessage"
      @continue-with-params="continueWithParams"
      @clear="clearMessages"
      @copy-code="copyCode"
    />
  </div>
</template>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

:root {
  --bg-primary: #fafcfa;
  --bg-secondary: #f1f7f2;
  --bg-card: #ffffff;
  --bg-card-hover: #edf6ef;
  --bg-input: #ffffff;
  --border-color: #e2eee5;
  --text-primary: #1c2b21;
  --text-secondary: #56685c;
  --text-muted: #8ba093;
  --accent: #16a34a;
  --accent-dim: #15803d;
  --accent-glow: rgba(22, 163, 74, 0.12);
  --blue: #0284c7;
  --blue-dim: #0369a1;
  --blue-glow: rgba(2, 132, 199, 0.1);
  --purple: #7c3aed;
  --orange: #d97706;
  --red: #dc2626;
  --user-bubble: #16a34a;
  --assistant-bubble: #f2f8f4;
  --scrollbar-thumb: #c9dcd0;
  --scrollbar-track: transparent;
  --radius-sm: 8px;
  --radius: 12px;
  --radius-lg: 16px;
  --radius-xl: 20px;
  --shadow: 0 4px 6px -1px rgba(28, 43, 33, 0.06);
  --shadow-lg: 0 10px 25px -5px rgba(28, 43, 33, 0.1);
  --transition: 0.2s ease;
}

html, body {
  height: 100%;
  overflow: hidden;
}

body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC',
    'Microsoft YaHei', 'Helvetica Neue', sans-serif;
  background: var(--bg-primary);
  color: var(--text-primary);
  -webkit-font-smoothing: antialiased;
}

#app {
  height: 100vh;
  overflow: hidden;
}

.app-container {
  display: flex;
  height: 100vh;
  overflow: hidden;
}

/* 滚动条样式 */
::-webkit-scrollbar {
  width: 6px;
}
::-webkit-scrollbar-track {
  background: var(--scrollbar-track);
}
::-webkit-scrollbar-thumb {
  background: var(--scrollbar-thumb);
  border-radius: 3px;
}
::-webkit-scrollbar-thumb:hover {
  background: #aecbb7;
}

/* 动画 */
@keyframes fadeInUp {
  from { opacity: 0; transform: translateY(12px); }
  to { opacity: 1; transform: translateY(0); }
}
@keyframes fadeIn {
  from { opacity: 0; }
  to { opacity: 1; }
}
@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.5; }
}
@keyframes spin {
  to { transform: rotate(360deg); }
}
@keyframes slideIn {
  from { opacity: 0; transform: translateX(-8px); }
  to { opacity: 1; transform: translateX(0); }
}
@keyframes blink {
  0%, 100% { opacity: 1; }
  50% { opacity: 0; }
}

.fade-in-up {
  animation: fadeInUp 0.3s ease forwards;
}
</style>
