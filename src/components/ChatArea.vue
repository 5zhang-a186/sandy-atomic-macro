<script setup>
import { ref, watch, nextTick } from 'vue'
import WelcomeScreen from './WelcomeScreen.vue'
import MessageItem from './MessageItem.vue'
import ThinkingProcess from './ThinkingProcess.vue'
import InputArea from './InputArea.vue'

const props = defineProps({
  messages: Array,
  isThinking: Boolean,
  thinkingSteps: Array,
  activeStepIndex: Number,
  streamingMessageId: String,
  hasMessages: Boolean,
  thinkingText: {
    type: String,
    default: '',
  },
})

const emit = defineEmits(['send', 'continue-with-params', 'clear', 'copyCode'])

const messagesContainer = ref(null)

// 自动滚动到底部
watch(
  () => [props.messages?.length, props.isThinking, props.streamingMessageId],
  async () => {
    await nextTick()
    if (messagesContainer.value) {
      messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
    }
  },
  { deep: true }
)

function handleSend(text) {
  emit('send', text)
}
</script>

<template>
  <div class="chat-area">
    <!-- 顶部信息栏 -->
    <header class="chat-header">
      <div class="header-left">
        <span class="header-agent-icon">
          <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M9.59 4.59A2 2 0 1 1 11 8H2"/>
            <path d="M12.59 19.41A2 2 0 1 0 14 16H2"/>
            <path d="M17.73 7.73A2.5 2.5 0 1 1 19.5 12H2"/>
          </svg>
        </span>
        <div>
          <div class="header-title">Sandy</div>
          <div class="header-subtitle">业务问答与 RPA 代码助手</div>
        </div>
      </div>
      <div class="header-right">
        <button class="header-btn" @click="emit('clear')" v-if="hasMessages" title="清空对话">
          清空
        </button>
      </div>
    </header>

    <!-- 消息区域 -->
    <div class="messages-container" ref="messagesContainer">
      <!-- 欢迎页面 -->
      <WelcomeScreen
        v-if="!hasMessages && !isThinking"
        @send="handleSend"
      />

      <!-- 消息列表 -->
      <div class="messages-list" v-if="hasMessages || isThinking">
        <MessageItem
          v-for="msg in messages"
          :key="msg.id"
          :message="msg"
          :is-streaming="msg.id === streamingMessageId"
          @copy-code="emit('copyCode', $event)"
          @submit-params="emit('continue-with-params', $event.messageId, $event.params)"
        />

        <!-- 思考过程指示器 -->
        <ThinkingProcess
          v-if="isThinking"
          :steps="thinkingSteps"
          :active-step-index="activeStepIndex"
          :thinking-text="thinkingText"
          :is-streaming="!!streamingMessageId"
        />
      </div>
    </div>

    <!-- 输入区域 -->
    <InputArea
      :disabled="isThinking"
      @send="handleSend"
    />
  </div>
</template>

<style scoped>
.chat-area {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
  height: 100vh;
  background: var(--bg-primary);
}

.chat-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 24px;
  border-bottom: 1px solid var(--border-color);
  background: rgba(255, 255, 255, 0.85);
  backdrop-filter: blur(12px);
  flex-shrink: 0;
  z-index: 5;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.header-agent-icon {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 38px;
  height: 38px;
  border-radius: 10px;
  background: var(--accent-glow);
  color: var(--accent);
}

.header-title {
  font-size: 15px;
  font-weight: 600;
}

.header-subtitle {
  font-size: 11px;
  color: var(--text-muted);
  margin-top: 2px;
}

.header-right {
  display: flex;
  gap: 8px;
}

.header-btn {
  padding: 6px 14px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border-color);
  background: var(--bg-card);
  color: var(--text-secondary);
  cursor: pointer;
  font-size: 12px;
  transition: var(--transition);
}

.header-btn:hover {
  background: var(--bg-card-hover);
  color: var(--text-primary);
}

.messages-container {
  flex: 1;
  overflow-y: auto;
  padding: 20px 24px;
}

.messages-list {
  max-width: 860px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
</style>
