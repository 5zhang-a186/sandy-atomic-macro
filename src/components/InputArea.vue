<script setup>
import { ref, nextTick } from 'vue'

defineProps({
  disabled: Boolean,
})

const emit = defineEmits(['send'])

const inputText = ref('')
const textareaRef = ref(null)

function handleSend() {
  const text = inputText.value.trim()
  if (!text) return
  emit('send', text)
  inputText.value = ''
  nextTick(() => {
    if (textareaRef.value) {
      textareaRef.value.style.height = 'auto'
    }
  })
}

function handleKeydown(e) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault()
    handleSend()
  }
}

function autoResize() {
  const el = textareaRef.value
  if (el) {
    el.style.height = 'auto'
    el.style.height = Math.min(el.scrollHeight, 150) + 'px'
  }
}
</script>

<template>
  <div class="input-area">
    <div class="input-container">
      <div class="input-row">
        <textarea
          ref="textareaRef"
          v-model="inputText"
          class="chat-input"
          placeholder="请输入业务问题，或描述需要生成代码的工作任务"
          :disabled="disabled"
          @keydown="handleKeydown"
          @input="autoResize"
          rows="1"
        ></textarea>
        <button
          class="send-btn"
          :class="{ disabled: !inputText.trim() || disabled }"
          :disabled="!inputText.trim() || disabled"
          @click="handleSend"
        >
          <span v-if="!disabled">发送</span>
          <span v-else class="send-spinner"></span>
        </button>
      </div>
      <div class="input-hint">
        <span>Enter 发送 · Shift+Enter 换行</span>
        <span class="input-model-badge">
          {{ disabled ? '处理中...' : '就绪' }}
        </span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.input-area {
  padding: 16px 24px 20px;
  border-top: 1px solid var(--border-color);
  background: rgba(255, 255, 255, 0.85);
  backdrop-filter: blur(12px);
  flex-shrink: 0;
}

.input-container {
  max-width: 860px;
  margin: 0 auto;
}

.input-row {
  display: flex;
  gap: 10px;
  align-items: flex-end;
}

.chat-input {
  flex: 1;
  padding: 12px 18px;
  border-radius: var(--radius-lg);
  border: 1px solid var(--border-color);
  background: var(--bg-input);
  color: var(--text-primary);
  font-size: 14px;
  font-family: inherit;
  line-height: 1.5;
  resize: none;
  outline: none;
  transition: var(--transition);
  min-height: 44px;
  max-height: 150px;
}

.chat-input:focus {
  border-color: var(--accent-dim);
  box-shadow: 0 0 0 3px var(--accent-glow);
}

.chat-input::placeholder {
  color: var(--text-muted);
}

.chat-input:disabled {
  opacity: 0.6;
}

.send-btn {
  width: 70px;
  height: 44px;
  border-radius: var(--radius);
  border: none;
  background: linear-gradient(135deg, var(--accent), var(--accent-dim));
  color: #fff;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: var(--transition);
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
}

.send-btn:hover:not(.disabled) {
  box-shadow: 0 4px 15px var(--accent-glow);
  transform: translateY(-1px);
}

.send-btn.disabled {
  background: var(--bg-card);
  color: var(--text-muted);
  cursor: not-allowed;
}

.send-spinner {
  width: 18px;
  height: 18px;
  border: 2px solid rgba(255,255,255,0.2);
  border-top-color: var(--text-muted);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

.input-hint {
  display: flex;
  justify-content: space-between;
  margin-top: 8px;
  font-size: 11px;
  color: var(--text-muted);
}

.input-model-badge {
  font-weight: 500;
  color: var(--accent);
}
</style>
