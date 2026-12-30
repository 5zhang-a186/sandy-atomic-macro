<script setup>
import { ref, computed, nextTick, watch } from 'vue'

const props = defineProps({
  code: String,
  isStreaming: Boolean,
})

const emit = defineEmits(['copy'])

const copied = ref(false)
const codeContainer = ref(null)

// 代码按行拆分，用于显示行号
const codeLines = computed(() => {
  if (!props.code) return []
  return props.code.split('\n')
})

// 总行数
const lineCount = computed(() => codeLines.value.length)

// 流式生成时自动滚动到底部
watch(() => props.code, () => {
  if (props.isStreaming && codeContainer.value) {
    nextTick(() => {
      codeContainer.value.scrollTop = codeContainer.value.scrollHeight
    })
  }
})

function handleCopy() {
  emit('copy')
  copied.value = true
  setTimeout(() => { copied.value = false }, 2000)
}
</script>

<template>
  <div class="code-block-wrapper">
    <div class="code-block-header">
      <div class="code-header-left">
        <span class="code-dot red"></span>
        <span class="code-dot yellow"></span>
        <span class="code-dot green"></span>
        <span class="code-lang">Python</span>
      </div>
      <div class="code-actions">
        <span v-if="isStreaming" class="streaming-badge">
          <span class="streaming-dot"></span>
          生成中 · {{ lineCount }} 行
        </span>
        <button class="copy-btn" :class="{ copied }" @click="handleCopy" v-if="!isStreaming">
          {{ copied ? '已复制' : '复制' }}
        </button>
      </div>
    </div>
    <div class="code-block" ref="codeContainer">
      <div class="code-content">
        <!-- 行号列 -->
        <div class="line-numbers">
          <div
            v-for="(line, idx) in codeLines"
            :key="idx"
            class="line-num"
            :class="{ 'current-line': isStreaming && idx === lineCount - 1 }"
          >
            {{ idx + 1 }}
          </div>
        </div>
        <!-- 代码内容 -->
        <pre class="code-pre"><code>{{ code }}</code><span v-if="isStreaming" class="cursor-blink"></span></pre>
      </div>
    </div>
    <!-- 流式进度条 -->
    <div v-if="isStreaming" class="streaming-progress">
      <div class="streaming-progress-bar"></div>
    </div>
  </div>
</template>

<style scoped>
.code-block-wrapper {
  margin: 12px 0;
  border-radius: 10px;
  overflow: hidden;
  border: 1px solid var(--border-color);
  background: #1e293b;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.1);
}

.code-block-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 16px;
  background: #334155;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
}

.code-header-left {
  display: flex;
  align-items: center;
  gap: 8px;
}

.code-dot {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  display: inline-block;
}
.code-dot.red { background: #ef4444; }
.code-dot.yellow { background: #eab308; }
.code-dot.green { background: #22c55e; }

.code-lang {
  font-size: 12px;
  color: #94a3b8;
  font-weight: 500;
  margin-left: 8px;
  font-family: 'JetBrains Mono', 'Fira Code', monospace;
}

.code-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.streaming-badge {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 11px;
  padding: 3px 10px;
  border-radius: 12px;
  background: rgba(34, 197, 94, 0.15);
  color: #4ade80;
  font-weight: 500;
}

.streaming-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #4ade80;
  animation: pulse 1s infinite;
}

.copy-btn {
  font-size: 11px;
  padding: 4px 12px;
  border-radius: 6px;
  border: 1px solid rgba(255, 255, 255, 0.15);
  background: rgba(255, 255, 255, 0.05);
  color: #cbd5e1;
  cursor: pointer;
  transition: all 0.2s;
}

.copy-btn:hover {
  background: rgba(255, 255, 255, 0.1);
  color: #fff;
}

.copy-btn.copied {
  border-color: #22c55e;
  color: #4ade80;
}

.code-block {
  max-height: 500px;
  overflow-y: auto;
  overflow-x: auto;
}

.code-content {
  display: flex;
  padding: 14px 0;
}

.line-numbers {
  padding: 0 12px 0 16px;
  text-align: right;
  user-select: none;
  border-right: 1px solid rgba(255, 255, 255, 0.08);
  margin-right: 12px;
  flex-shrink: 0;
}

.line-num {
  font-family: 'JetBrains Mono', 'Fira Code', 'Consolas', monospace;
  font-size: 12.5px;
  line-height: 1.75;
  color: #475569;
  transition: color 0.2s;
}

.line-num.current-line {
  color: #4ade80;
  font-weight: 600;
}

.code-pre {
  margin: 0;
  padding-right: 16px;
  font-family: 'JetBrains Mono', 'Fira Code', 'Cascadia Code', 'Consolas', 'Monaco', monospace;
  font-size: 12.5px;
  line-height: 1.75;
  color: #e2e8f0;
  white-space: pre;
  flex: 1;
}

.cursor-blink {
  display: inline-block;
  width: 7px;
  height: 16px;
  margin-left: 2px;
  vertical-align: text-bottom;
  background: #4ade80;
  animation: blink 0.8s infinite;
  box-shadow: 0 0 8px rgba(74, 222, 128, 0.6);
}

/* 流式进度条 */
.streaming-progress {
  height: 2px;
  background: rgba(255, 255, 255, 0.05);
  overflow: hidden;
}

.streaming-progress-bar {
  height: 100%;
  width: 40%;
  background: linear-gradient(90deg, transparent, #4ade80, transparent);
  animation: progressShine 1.5s linear infinite;
}

@keyframes progressShine {
  0% { transform: translateX(-100%); }
  100% { transform: translateX(350%); }
}

/* 滚动条 */
.code-block::-webkit-scrollbar {
  width: 6px;
  height: 6px;
}
.code-block::-webkit-scrollbar-track {
  background: transparent;
}
.code-block::-webkit-scrollbar-thumb {
  background: rgba(255, 255, 255, 0.15);
  border-radius: 3px;
}
.code-block::-webkit-scrollbar-thumb:hover {
  background: rgba(255, 255, 255, 0.25);
}
</style>
