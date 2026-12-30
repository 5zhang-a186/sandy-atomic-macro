<script setup>
import { ref, computed } from 'vue'
import CodeBlock from './CodeBlock.vue'

const props = defineProps({
  message: Object,
  isStreaming: Boolean,
})

const emit = defineEmits(['copyCode', 'submitParams'])

const showActions = ref(false)
const showThinking = ref(false) // 思考过程展开/收起

// 是否有可展示的思考内容
const hasThinking = computed(() => {
  const t = props.message?.thinkingText || ''
  return t && t.trim().length > 0
})

// 代码是否展开（默认收起，点击"查看代码"才展开）
const showCode = ref(false)

function toggleCode() {
  showCode.value = !showCode.value
}

// 代码行数（用于显示）
const codeLineCount = computed(() => {
  if (!props.message?.code) return 0
  return props.message.code.split('\n').length
})

// ---- need_info 结构化表单：每项一个输入框，按 category 分组 ----
// 表单值（v-model 收集，key 为字段 param）
const formValues = ref({})
// 必填项校验失败提示
const formError = ref('')

// 按 category 分组后的字段列表（保持字段原始顺序）
const fieldGroups = computed(() => {
  const fields = props.message?.needInfo?.fields || []
  const groups = []
  const map = new Map()
  for (const f of fields) {
    const cat = f.category || '其他信息'
    if (!map.has(cat)) {
      map.set(cat, [])
      groups.push({ category: cat, fields: map.get(cat) })
    }
    map.get(cat).push(f)
  }
  return groups
})

// 提交表单：收集所有已填字段 → 以 params 回传后端继续生成
function submitForm() {
  const fields = props.message?.needInfo?.fields || []
  formError.value = ''
  const params = {}
  for (const f of fields) {
    const val = (formValues.value[f.param] || '').trim()
    if (!val && f.required) {
      formError.value = `请填写必填项：${f.question}`
      return
    }
    if (val) params[f.param] = val
  }
  emit('submitParams', { messageId: props.message.id, params })
}

function formatTime(timestamp) {
  if (!timestamp) return ''
  const d = new Date(timestamp)
  return d.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
}

function formatDuration(value) {
  if (value === null || value === undefined) return '--'
  return value >= 1000 ? `${(value / 1000).toFixed(2)} s` : `${Math.round(value)} ms`
}
</script>

<template>
  <div
    class="message-item"
    :class="[message.role, { streaming: isStreaming }]"
    @mouseenter="showActions = true"
    @mouseleave="showActions = false"
  >
    <!-- 头像 -->
    <div class="message-avatar" :class="message.role">
      <span v-if="message.role === 'user'" class="avatar-text">我</span>
      <svg v-else viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
        <path d="M9.59 4.59A2 2 0 1 1 11 8H2"/>
        <path d="M12.59 19.41A2 2 0 1 0 14 16H2"/>
        <path d="M17.73 7.73A2.5 2.5 0 1 1 19.5 12H2"/>
      </svg>
    </div>

    <!-- 消息内容 -->
    <div class="message-body">
      <div class="message-header">
        <span class="message-role">
          {{ message.role === 'user' ? '我' : 'Sandy' }}
        </span>
        <span class="message-time">{{ formatTime(message.timestamp) }}</span>
      </div>

      <!-- 思考过程（可折叠，仅助手消息且有内容时显示） -->
      <div
        v-if="message.role === 'assistant' && hasThinking"
        class="thinking-block"
        :class="{ expanded: showThinking }"
      >
        <button class="thinking-toggle" @click="showThinking = !showThinking">
          <span class="thinking-icon">💭</span>
          <span class="thinking-label">思考过程</span>
          <span class="thinking-arrow">{{ showThinking ? '▲' : '▼' }}</span>
        </button>
        <div v-if="showThinking" class="thinking-body">
          {{ message.thinkingText }}
          <span v-if="isStreaming && !message.code" class="thinking-cursor-blink"></span>
        </div>
      </div>

      <!-- 文本内容 -->
      <div class="message-text" v-if="message.content">
        {{ message.content }}
        <span v-if="isStreaming && !message.code" class="cursor-blink"></span>
      </div>

      <div v-if="message.notice" class="message-notice">
        {{ message.notice }}
      </div>

      <div v-if="message.role === 'assistant' && message.timing" class="timing-panel">
        <span>检索 {{ formatDuration(message.timing.retrieval_ms) }}</span>
        <span>首字 {{ formatDuration(message.timing.first_token_ms) }}</span>
        <span>模型 {{ formatDuration(message.timing.model_ms) }}</span>
        <span>组装 {{ formatDuration(message.timing.assembly_ms) }}</span>
        <span>总计 {{ formatDuration(message.timing.total_ms) }}</span>
        <span v-if="message.timing.planner_source">规划 {{ message.timing.planner_source === 'case-rule-fallback' ? '案例规则降级' : '模型' }}</span>
      </div>

      <!-- 代码块：流式生成中直接显示，生成完后收起在交付卡片里 -->

      <!-- 流式生成中：直接显示代码块（打字机效果） -->
      <CodeBlock
        v-if="message.code && isStreaming"
        :code="message.code"
        :is-streaming="isStreaming"
        @copy="emit('copyCode', message.code)"
      />

      <!-- 生成完成：显示友好的交付卡片，代码默认收起 -->
      <div v-if="message.code && !isStreaming" class="deliver-card">
        <div class="deliver-icon">
          <svg viewBox="0 0 24 24" width="28" height="28" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
            <polyline points="14 2 14 8 20 8"/>
            <path d="m9 15 2 2 4-4"/>
          </svg>
        </div>
        <div class="deliver-info">
          <div class="deliver-title">原子宏代码已生成</div>
          <div class="deliver-meta">
            <span class="meta-item">
              <span class="meta-icon">📄</span>
              <span>{{ codeLineCount }} 行 Python 代码</span>
            </span>
            <span class="meta-item" v-if="message.savedPath">
              <span class="meta-icon">📁</span>
              <span class="meta-path">{{ message.savedPath }}</span>
            </span>
          </div>
        </div>
        <div class="deliver-actions">
          <button class="deliver-btn primary" @click="toggleCode">
            <span>{{ showCode ? '收起代码' : '查看代码' }}</span>
          </button>
          <button class="deliver-btn" @click="emit('copyCode', message.code)">
            <span>复制</span>
          </button>
        </div>
      </div>

      <!-- 生成完成后的展开代码块 -->
      <div v-if="message.code && !isStreaming && showCode" class="code-expand">
        <CodeBlock
          :code="message.code"
          :is-streaming="false"
          @copy="emit('copyCode', message.code)"
        />
      </div>

      <!-- 需要补充运行时信息：结构化表单（每项一个输入框） -->
      <div v-if="message.needInfo && message.needInfo.fields?.length && !isStreaming" class="info-form">
        <div class="info-form-title">请补充以下运行时信息</div>
        <div v-for="group in fieldGroups" :key="group.category" class="form-group">
          <div class="form-group-title">{{ group.category }}</div>
          <div v-for="f in group.fields" :key="f.param" class="form-field">
            <label class="form-label">
              {{ f.question }}
              <span v-if="f.required" class="required-mark">*</span>
            </label>
            <input
              v-model="formValues[f.param]"
              class="form-input"
              :type="f.sensitive ? 'password' : 'text'"
              :placeholder="f.sensitive ? '请输入密码' : '请输入'"
            />
          </div>
        </div>
        <div v-if="formError" class="form-error">{{ formError }}</div>
        <button class="submit-params-btn" @click="submitForm">
          提交并继续生成
        </button>
      </div>

    </div>
  </div>
</template>

<style scoped>
.message-item {
  display: flex;
  gap: 14px;
  padding: 16px 0;
  animation: fadeInUp 0.3s ease;
}

.message-item.streaming {
  animation: none;
}

.message-item.assistant {
  background: var(--assistant-bubble);
  margin: 0 -24px;
  padding: 16px 24px;
  border-radius: 0;
}

.message-avatar {
  width: 36px;
  height: 36px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
  flex-shrink: 0;
  background: var(--accent-glow);
  color: var(--accent);
}

.message-avatar.user {
  background: var(--user-bubble);
  color: #fff;
  font-weight: 600;
}

.message-body {
  flex: 1;
  min-width: 0;
}

.message-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 6px;
}

.message-role {
  font-weight: 600;
  font-size: 14px;
  display: flex;
  align-items: center;
  gap: 8px;
}

.message-time {
  font-size: 11px;
  color: var(--text-muted);
}

/* 思考过程折叠块 */
.thinking-block {
  margin-bottom: 12px;
  border: 1px solid var(--border-color);
  border-radius: var(--radius-sm);
  background: var(--bg-secondary);
  overflow: hidden;
  transition: var(--transition);
}

.thinking-block.expanded {
  border-color: rgba(22, 163, 74, 0.25);
}

.thinking-toggle {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  border: none;
  background: transparent;
  cursor: pointer;
  font-size: 12px;
  color: var(--text-secondary);
  text-align: left;
  transition: var(--transition);
}

.thinking-toggle:hover {
  background: var(--bg-card-hover);
  color: var(--text-primary);
}

.thinking-icon {
  font-size: 13px;
}

.thinking-label {
  font-weight: 500;
  flex: 1;
}

.thinking-arrow {
  font-size: 9px;
  color: var(--text-muted);
}

.thinking-body {
  padding: 10px 14px;
  border-top: 1px solid var(--border-color);
  font-size: 12px;
  line-height: 1.65;
  color: var(--text-secondary);
  white-space: pre-wrap;
  word-break: break-word;
  background: rgba(255, 255, 255, 0.5);
  animation: fadeIn 0.2s ease;
}

.thinking-cursor-blink {
  display: inline-block;
  width: 6px;
  height: 12px;
  margin-left: 1px;
  vertical-align: text-bottom;
  background: var(--accent);
  animation: blink 1s infinite;
}

.message-text {
  font-size: 14px;
  line-height: 1.7;
  color: var(--text-primary);
  white-space: pre-wrap;
  word-break: break-word;
}

.message-notice {
  margin-top: 10px;
  padding: 9px 12px;
  border-radius: 8px;
  border: 1px solid #fde68a;
  background: #fffbeb;
  color: #92400e;
  font-size: 12px;
  line-height: 1.5;
}

.timing-panel {
  display: flex;
  flex-wrap: wrap;
  gap: 6px 12px;
  margin-top: 10px;
  font-size: 11px;
  color: var(--text-muted);
}

.cursor-blink {
  display: inline-block;
  width: 8px;
  height: 15px;
  margin-left: 2px;
  vertical-align: text-bottom;
  background: var(--accent);
  animation: blink 1s infinite;
}

/* 操作按钮 */
.message-actions {
  display: flex;
  gap: 8px;
  margin-top: 12px;
  animation: fadeIn 0.2s ease;
}

/* need_info 结构化表单 */
.info-form {
  margin-top: 14px;
  padding: 14px 16px;
  border: 1px solid var(--border-color);
  border-radius: var(--radius);
  background: var(--bg-card);
}

.info-form-title {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 12px;
}

.form-group {
  margin-bottom: 12px;
}

.form-group-title {
  font-size: 11px;
  font-weight: 600;
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: 0.4px;
  margin-bottom: 8px;
}

.form-field {
  display: flex;
  flex-direction: column;
  gap: 4px;
  margin-bottom: 10px;
}

.form-label {
  font-size: 12px;
  color: var(--text-secondary);
}

.required-mark {
  color: var(--red);
  margin-left: 2px;
}

.form-input {
  padding: 8px 10px;
  border: 1px solid var(--border-color);
  border-radius: var(--radius-sm);
  background: var(--bg-input);
  font-size: 13px;
  color: var(--text-primary);
  transition: var(--transition);
  outline: none;
}

.form-input:focus {
  border-color: var(--accent);
  box-shadow: 0 0 0 3px var(--accent-glow);
}

.form-error {
  font-size: 12px;
  color: var(--red);
  margin-bottom: 8px;
}

.submit-params-btn {
  width: 100%;
  padding: 9px 0;
  border: none;
  border-radius: var(--radius-sm);
  background: var(--accent);
  color: #fff;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  transition: var(--transition);
}

.submit-params-btn:hover {
  background: var(--accent-dim);
}

.submit-params-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.action-btn {
  padding: 6px 14px;
  border-radius: 6px;
  border: 1px solid var(--border-color);
  background: var(--bg-card);
  color: var(--text-secondary);
  cursor: pointer;
  font-size: 12px;
  transition: var(--transition);
}

.action-btn:hover {
  background: var(--bg-card-hover);
  color: var(--text-primary);
}

.save-btn:hover {
  border-color: var(--accent-dim);
  color: var(--accent);
}

.run-btn:hover {
  border-color: var(--blue);
  color: var(--blue);
}

/* ---- 交付卡片（生成完成后展示） ---- */
.deliver-card {
  margin-top: 12px;
  padding: 18px 20px;
  border-radius: 14px;
  background: linear-gradient(135deg, #f0fdf4 0%, #ecfdf5 50%, #f0fdfa 100%);
  border: 1px solid #bbf7d0;
  box-shadow: 0 4px 16px rgba(22, 163, 74, 0.08);
  display: flex;
  flex-direction: column;
  gap: 12px;
  animation: fadeInUp 0.4s ease;
}

.deliver-icon {
  width: 52px;
  height: 52px;
  border-radius: 14px;
  background: linear-gradient(135deg, var(--accent) 0%, #059669 100%);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 4px 12px rgba(22, 163, 74, 0.3);
  flex-shrink: 0;
}

.deliver-info {
  flex: 1;
  min-width: 0;
}

.deliver-title {
  font-size: 16px;
  font-weight: 700;
  color: var(--text-primary);
  margin-bottom: 4px;
}

.deliver-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 14px;
  font-size: 12px;
  color: var(--text-secondary);
}

.meta-item {
  display: flex;
  align-items: center;
  gap: 4px;
}

.meta-icon {
  font-size: 12px;
}

.meta-path {
  font-family: 'JetBrains Mono', 'Consolas', monospace;
  font-size: 11px;
  background: rgba(255, 255, 255, 0.6);
  padding: 1px 6px;
  border-radius: 4px;
  max-width: 260px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.deliver-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 4px;
}

.deliver-btn {
  padding: 8px 16px;
  border-radius: 10px;
  border: 1px solid #86efac;
  background: rgba(255, 255, 255, 0.7);
  color: var(--accent-dim);
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
  display: inline-flex;
  align-items: center;
  gap: 5px;
}

.deliver-btn:hover {
  background: #fff;
  border-color: var(--accent);
  color: var(--accent);
  transform: translateY(-1px);
  box-shadow: 0 2px 8px rgba(22, 163, 74, 0.15);
}

.deliver-btn.primary {
  background: var(--accent);
  color: #fff;
  border-color: var(--accent);
}

.deliver-btn.primary:hover {
  background: #059669;
  border-color: #059669;
  color: #fff;
}

.deliver-btn.accent {
  background: linear-gradient(135deg, #0ea5e9 0%, #0284c7 100%);
  color: #fff;
  border-color: #0ea5e9;
}

.deliver-btn.accent:hover {
  background: linear-gradient(135deg, #0284c7 0%, #0369a1 100%);
  border-color: #0284c7;
  color: #fff;
}

/* 展开的代码块 */
.code-expand {
  margin-top: 10px;
  animation: fadeIn 0.25s ease;
}
</style>
