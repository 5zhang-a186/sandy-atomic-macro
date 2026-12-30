<script setup>
import { ref, computed } from 'vue'

const props = defineProps({
  steps: Array,
  activeStepIndex: Number,
  thinkingText: {
    type: String,
    default: '',
  },
  isStreaming: {
    type: Boolean,
    default: false,
  },
})

// 思考内容展开/收起
const showThinking = ref(false)

function toggleThinking() {
  showThinking.value = !showThinking.value
}

// 是否有可展开的思考内容
const hasThinkingContent = computed(() => {
  return props.thinkingText && props.thinkingText.trim().length > 0
})

// 步骤图标（按状态返回不同图标）
function stepIcon(step) {
  if (step.status === 'done') return '✓'
  if (step.status === 'waiting') return '⏸'
  if (step.status === 'running') return ''
  return ''
}

// 步骤状态对应的 CSS 类
function stepClass(step) {
  return {
    'step-done': step.status === 'done',
    'step-running': step.status === 'running',
    'step-waiting': step.status === 'waiting',
    'step-error': step.status === 'error',
    'step-pending': step.status === 'pending' || !step.status,
  }
}
</script>

<template>
  <div class="thinking-process fade-in-up">
    <div class="thinking-header">
      <div class="thinking-title-row">
        <span class="thinking-spinner"></span>
        <span class="thinking-title">Sandy 正在处理</span>
        <span class="thinking-dots">
          <span class="dot">.</span><span class="dot">.</span><span class="dot">.</span>
        </span>
      </div>
      <span class="thinking-spacer"></span>
      <!-- 展开思考内容按钮 -->
      <button
        v-if="hasThinkingContent"
        class="thinking-toggle-btn"
        @click="toggleThinking"
      >
        <span class="toggle-icon">{{ showThinking ? '−' : '+' }}</span>
        <span class="toggle-text">{{ showThinking ? '收起' : '查看推理' }}</span>
      </button>
    </div>

    <!-- 步骤时间线 -->
    <div class="thinking-timeline">
      <div
        v-for="(step, index) in steps"
        :key="step.index || index"
        class="timeline-item"
        :class="stepClass(step)"
      >
        <!-- 左侧连接线 -->
        <div class="timeline-connector" v-if="index > 0">
          <div class="connector-line" :class="{ active: step.status !== 'pending' }"></div>
        </div>
        <div class="timeline-connector placeholder" v-else></div>

        <!-- 步骤内容 -->
        <div class="step-body">
          <div class="step-icon" :class="stepClass(step)">
            <span v-if="step.status === 'done'" class="icon-check">✓</span>
            <span v-else-if="step.status === 'error'" class="icon-error">✕</span>
            <span v-else-if="step.status === 'waiting'" class="icon-wait">⏸</span>
            <span v-else-if="step.status === 'running'" class="icon-spinner"></span>
            <span v-else class="icon-dot">●</span>
          </div>
          <div class="step-content">
            <div class="step-title">{{ step.title || step.text || '处理中…' }}</div>
            <div class="step-detail" v-if="step.detail">
              {{ step.detail }}
              <span v-if="step.status === 'running'" class="step-cursor"></span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 思考过程内容（可展开） -->
    <div
      v-if="showThinking && hasThinkingContent"
      class="thinking-content"
    >
      <div class="thinking-content-header">
        <span>💭 详细推理过程</span>
        <span v-if="isStreaming" class="thinking-streaming-badge">生成中</span>
      </div>
      <div class="thinking-content-body">
        {{ thinkingText }}
        <span v-if="isStreaming" class="thinking-cursor"></span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.thinking-process {
  max-width: 540px;
  margin: 8px 0 8px 50px;
  padding: 16px 20px 18px;
  border-radius: 14px;
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  box-shadow: var(--shadow);
}

.thinking-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 14px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--border-color);
}

.thinking-title-row {
  display: flex;
  align-items: center;
  gap: 8px;
}

.thinking-spinner {
  width: 14px;
  height: 14px;
  border: 2px solid rgba(22, 163, 74, 0.2);
  border-top-color: var(--accent);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

.thinking-title {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-primary);
}

.thinking-dots {
  display: flex;
  gap: 1px;
  margin-left: 2px;
}

.thinking-dots .dot {
  animation: blink 1.4s infinite;
  font-size: 16px;
  font-weight: 700;
  color: var(--accent);
  line-height: 1;
}

.thinking-dots .dot:nth-child(2) { animation-delay: 0.2s; }
.thinking-dots .dot:nth-child(3) { animation-delay: 0.4s; }

.thinking-spacer {
  flex: 1;
}

/* 展开/收起按钮 */
.thinking-toggle-btn {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 4px 12px;
  border: 1px solid var(--border-color);
  border-radius: 14px;
  background: var(--bg-secondary);
  color: var(--text-secondary);
  font-size: 11px;
  cursor: pointer;
  transition: var(--transition);
}

.thinking-toggle-btn:hover {
  background: var(--accent-glow);
  color: var(--accent);
  border-color: rgba(22, 163, 74, 0.3);
}

.toggle-icon {
  font-weight: 700;
  font-size: 12px;
  line-height: 1;
}

.toggle-text {
  font-weight: 500;
}

/* ---- 时间线 ---- */
.thinking-timeline {
  display: flex;
  flex-direction: column;
  gap: 0;
}

.timeline-item {
  display: flex;
  align-items: flex-start;
  gap: 0;
  animation: slideInUp 0.3s ease;
}

/* 左侧连接线 */
.timeline-connector {
  width: 20px;
  flex-shrink: 0;
  position: relative;
  height: 100%;
  min-height: 32px;
}

.timeline-connector.placeholder {
  width: 20px;
}

.connector-line {
  position: absolute;
  left: 50%;
  top: -10px;
  bottom: 50%;
  width: 2px;
  background: var(--border-color);
  transform: translateX(-50%);
  transition: background 0.3s;
}

.connector-line.active {
  background: var(--accent);
}

/* 步骤主体 */
.step-body {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  flex: 1;
  padding-bottom: 14px;
}

.timeline-item:last-child .step-body {
  padding-bottom: 0;
}

/* 步骤图标 */
.step-icon {
  width: 22px;
  height: 22px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  font-size: 11px;
  font-weight: 700;
  transition: all 0.3s;
  margin-top: 1px;
}

.step-done .step-icon {
  background: var(--accent);
  color: #fff;
  box-shadow: 0 2px 8px rgba(22, 163, 74, 0.3);
}

.step-running .step-icon {
  background: #fff;
  border: 2px solid var(--accent);
  box-shadow: 0 0 0 4px var(--accent-glow);
}

.step-waiting .step-icon {
  background: #fff7ed;
  color: #f59e0b;
  border: 2px solid #fcd34d;
}

.step-error .step-icon {
  background: #fef2f2;
  color: #ef4444;
  border: 2px solid #fca5a5;
}

.step-pending .step-icon {
  background: var(--bg-secondary);
  color: var(--text-muted);
  border: 1px solid var(--border-color);
}

.icon-spinner {
  width: 12px;
  height: 12px;
  border: 2px solid rgba(22, 163, 74, 0.2);
  border-top-color: var(--accent);
  border-radius: 50%;
  animation: spin 0.7s linear infinite;
}

.icon-check {
  color: #fff;
  font-size: 11px;
  line-height: 1;
}

.icon-wait {
  font-size: 10px;
  line-height: 1;
}

.icon-dot {
  font-size: 6px;
  line-height: 1;
  color: var(--text-muted);
}

/* 步骤文字 */
.step-content {
  flex: 1;
  min-width: 0;
}

.step-title {
  font-size: 13px;
  font-weight: 600;
  line-height: 1.4;
  color: var(--text-primary);
  margin-bottom: 2px;
}

.step-pending .step-title {
  color: var(--text-muted);
  font-weight: 500;
}

.step-waiting .step-title {
  color: #b45309;
}

.step-error .step-title {
  color: #b91c1c;
}

.step-pending .step-detail {
  font-size: 12px;
  line-height: 1.55;
  color: var(--text-secondary);
  word-break: break-word;
}

.step-running .step-detail {
  color: var(--accent-dim);
}

.step-error .step-detail {
  color: #dc2626;
}

.step-pending .step-detail {
  color: var(--text-muted);
  opacity: 0.6;
}

.step-cursor {
  display: inline-block;
  width: 5px;
  height: 12px;
  margin-left: 2px;
  vertical-align: text-bottom;
  background: var(--accent);
  animation: blink 0.8s infinite;
}

/* 思考内容展开区域 */
.thinking-content {
  margin-top: 14px;
  padding-top: 12px;
  border-top: 1px dashed var(--border-color);
  animation: fadeIn 0.25s ease;
}

.thinking-content-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 10px;
  font-size: 12px;
  font-weight: 600;
  color: var(--text-secondary);
}

.thinking-streaming-badge {
  font-size: 10px;
  padding: 1px 8px;
  border-radius: 8px;
  background: var(--accent-glow);
  color: var(--accent);
  font-weight: 500;
  animation: pulse 1.5s infinite;
}

.thinking-content-body {
  max-height: 220px;
  overflow-y: auto;
  padding: 10px 12px;
  border-radius: 8px;
  background: var(--bg-secondary);
  font-size: 12px;
  line-height: 1.65;
  color: var(--text-secondary);
  white-space: pre-wrap;
  word-break: break-word;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Microsoft YaHei', sans-serif;
}

.thinking-cursor {
  display: inline-block;
  width: 6px;
  height: 12px;
  margin-left: 1px;
  vertical-align: text-bottom;
  background: var(--accent);
  animation: blink 1s infinite;
}

/* 滚动条 */
.thinking-content-body::-webkit-scrollbar {
  width: 4px;
}
.thinking-content-body::-webkit-scrollbar-track {
  background: transparent;
}
.thinking-content-body::-webkit-scrollbar-thumb {
  background: var(--scrollbar-thumb);
  border-radius: 2px;
}

/* 动画 */
@keyframes slideInUp {
  from {
    opacity: 0;
    transform: translateY(6px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}
</style>
