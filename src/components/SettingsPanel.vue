<script setup>
/**
 * SettingsPanel.vue —— 设置面板（右侧抽屉）
 *
 * 类似 IDE 设置界面：分"模型 / 智能体 / 规则"三个 Tab，
 * 支持增删改，配置持久化在浏览器 localStorage（由 useChat.js 的 CRUD 管理），
 * 发消息时随 /chat 请求带给后端 → 前端配置真实生效。
 */
import { ref, computed } from 'vue'

const props = defineProps({
  open: Boolean,        // 是否显示面板
  models: Array,        // 模型列表
  agents: Array,        // 智能体列表
  rules: Array,         // 规则列表
  selectedModelId: String,  // 当前选中的模型 ID
  selectedAgentId: String,  // 当前选中的智能体 ID
})

const emit = defineEmits([
  'close',
  'add-model', 'update-model', 'delete-model', 'select-model',
  'add-agent', 'update-agent', 'delete-agent', 'select-agent',
  'add-rule', 'update-rule', 'delete-rule',
])

// ---- 当前 Tab ----
const activeTab = ref('models')
const tabs = [
  { id: 'models', label: '模型' },
  { id: 'agents', label: '智能体' },
  { id: 'rules', label: '规则' },
]

// ---- 模型表单状态 ----
const modelForm = ref({ name: '', id: '', base_url: '', api_key: '', provider: '' })
const modelEditingIndex = ref(-1) // -1 = 新增模式；>=0 = 编辑第几个
const modelFormOpen = ref(false)

// ---- 智能体表单状态 ----
const agentForm = ref({ name: '', desc: '', system_prompt: '' })
const agentEditingIndex = ref(-1)
const agentFormOpen = ref(false)

// ---- 规则表单状态 ----
const ruleForm = ref('')
const ruleEditingIndex = ref(-1)
const ruleFormOpen = ref(false)

// ---- 根据 base_url 自动推断供应商（与后端 /models 逻辑一致） ----
function inferProvider(baseUrl) {
  const b = baseUrl || ''
  if (b.includes('volces.com')) return '火山方舟'
  if (b.includes('deepseek.com')) return 'DeepSeek'
  if (b.includes('openai.com')) return 'OpenAI'
  if (b.includes('127.0.0.1') || b.includes('localhost')) return '本地部署'
  return b ? 'OpenAI 兼容' : '自定义'
}

// ============================ 模型操作 ============================
function openNewModel() {
  modelForm.value = { name: '', id: '', base_url: '', api_key: '', provider: '自定义' }
  modelEditingIndex.value = -1
  modelFormOpen.value = true
}
function openEditModel(index) {
  const m = props.models[index]
  modelForm.value = { ...m }
  modelEditingIndex.value = index
  modelFormOpen.value = true
}
function submitModel() {
  // 必填校验：名称与模型 ID 至少要有
  if (!modelForm.value.name.trim()) return
  if (!modelForm.value.id.trim()) return
  const payload = {
    ...modelForm.value,
    name: modelForm.value.name.trim(),
    id: modelForm.value.id.trim(),
    provider: modelForm.value.provider || inferProvider(modelForm.value.base_url),
  }
  if (modelEditingIndex.value >= 0) emit('update-model', modelEditingIndex.value, payload)
  else emit('add-model', payload)
  modelFormOpen.value = false
}

// ============================ 智能体操作 ============================
function openNewAgent() {
  agentForm.value = { name: '', desc: '', system_prompt: '' }
  agentEditingIndex.value = -1
  agentFormOpen.value = true
}
function openEditAgent(index) {
  const a = props.agents[index]
  agentForm.value = { name: a.name, desc: a.desc, system_prompt: a.system_prompt || '' }
  agentEditingIndex.value = index
  agentFormOpen.value = true
}
function submitAgent() {
  if (!agentForm.value.name.trim()) return
  const payload = {
    ...agentForm.value,
    name: agentForm.value.name.trim(),
    desc: agentForm.value.desc.trim(),
    system_prompt: agentForm.value.system_prompt.trim(),
  }
  if (agentEditingIndex.value >= 0) emit('update-agent', agentEditingIndex.value, payload)
  else emit('add-agent', payload)
  agentFormOpen.value = false
}

// ============================ 规则操作 ============================
function openNewRule() {
  ruleForm.value = ''
  ruleEditingIndex.value = -1
  ruleFormOpen.value = true
}
function openEditRule(index) {
  ruleForm.value = props.rules[index].text
  ruleEditingIndex.value = index
  ruleFormOpen.value = true
}
function submitRule() {
  const text = ruleForm.value.trim()
  if (!text) return
  if (ruleEditingIndex.value >= 0) emit('update-rule', ruleEditingIndex.value, text)
  else emit('add-rule', text)
  ruleFormOpen.value = false
}

const activeTabLabel = computed(() => tabs.find((t) => t.id === activeTab.value)?.label || '')
</script>

<template>
  <!-- 遮罩 + 右侧抽屉 -->
  <Teleport to="body">
    <Transition name="fade">
      <div v-if="open" class="settings-overlay" @click.self="emit('close')">
        <Transition name="slide-right">
          <aside v-if="open" class="settings-drawer">
            <!-- 头部 -->
            <header class="drawer-header">
              <div class="header-left">
                <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                  <circle cx="12" cy="12" r="3"/>
                  <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/>
                </svg>
                <span class="drawer-title">设置</span>
              </div>
              <button class="close-btn" @click="emit('close')" title="关闭">
                <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                  <line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>
                </svg>
              </button>
            </header>

            <!-- Tab 导航 -->
            <nav class="drawer-tabs">
              <button
                v-for="t in tabs"
                :key="t.id"
                class="tab-btn"
                :class="{ active: activeTab === t.id }"
                @click="activeTab = t.id"
              >
                {{ t.label }}
                <span class="tab-count">{{ props[t.id].length }}</span>
              </button>
            </nav>

            <!-- 内容区 -->
            <div class="drawer-content">
              <!-- ============ 模型 Tab ============ -->
              <div v-if="activeTab === 'models'" class="tab-pane">
                <div class="pane-desc">
                  配置可用的模型。接口地址须为 OpenAI 兼容格式（/v1）；API Key 留空时使用 backend/.env 的密钥。
                </div>

                <!-- 模型表单（新增 / 编辑） -->
                <div v-if="modelFormOpen" class="form-card">
                  <div class="form-title">{{ modelEditingIndex >= 0 ? '编辑模型' : '新增模型' }}</div>
                  <label class="field">
                    <span class="field-label">显示名称 <em>*</em></span>
                    <input v-model="modelForm.name" class="input" placeholder="如：火山方舟 DeepSeek" />
                  </label>
                  <label class="field">
                    <span class="field-label">模型 ID <em>*</em></span>
                    <input v-model="modelForm.id" class="input" placeholder="如：deepseek-chat 或 ep-xxxxxxxx" />
                  </label>
                  <label class="field">
                    <span class="field-label">接口地址 Base URL</span>
                    <input v-model="modelForm.base_url" class="input" placeholder="如：https://ark.cn-beijing.volces.com/api/v3" />
                  </label>
                  <label class="field">
                    <span class="field-label">API Key</span>
                    <input v-model="modelForm.api_key" class="input" type="password" placeholder="留空 = 使用后端 .env 的密钥" />
                  </label>
                  <label class="field">
                    <span class="field-label">供应商（自动推断，可改）</span>
                    <input v-model="modelForm.provider" class="input" placeholder="如：火山方舟 / DeepSeek / OpenAI / 本地部署" />
                  </label>
                  <div class="form-actions">
                    <button class="btn btn-ghost" @click="modelFormOpen = false">取消</button>
                    <button class="btn btn-primary" @click="submitModel">保存</button>
                  </div>
                </div>

                <!-- 模型列表 -->
                <div v-else class="item-list">
                  <div class="list-header">
                    <span class="list-count">共 {{ models.length }} 个模型</span>
                    <button class="btn btn-primary btn-sm" @click="openNewModel">+ 新增模型</button>
                  </div>
                  <div v-for="(m, i) in models" :key="m.id" class="item-card" :class="{ active: selectedModelId === m.id }">
                    <div class="item-main">
                      <div class="item-title">
                        {{ m.name }}
                        <span v-if="selectedModelId === m.id" class="badge-active">使用中</span>
                      </div>
                      <div class="item-sub">{{ m.id }}</div>
                      <div class="item-tags">
                        <span class="tag">{{ m.provider || '未分类' }}</span>
                        <span v-if="m.base_url" class="tag tag-muted">{{ m.base_url }}</span>
                        <span class="tag tag-key" :class="{ ok: m.api_key, empty: !m.api_key }">
                          {{ m.api_key ? '已填 Key' : '用后端 Key' }}
                        </span>
                      </div>
                    </div>
                    <div class="item-actions">
                      <button v-if="selectedModelId !== m.id" class="btn btn-primary btn-sm" @click="emit('select-model', m.id)">使用</button>
                      <button class="btn btn-ghost btn-sm" @click="openEditModel(i)">编辑</button>
                      <button class="btn btn-danger btn-sm" @click="emit('delete-model', i)">删除</button>
                    </div>
                  </div>
                </div>
              </div>

              <!-- ============ 智能体 Tab ============ -->
              <div v-if="activeTab === 'agents'" class="tab-pane">
                <div class="pane-desc">
                  智能体决定"角色口吻"。填写的系统提示词（system_prompt）会随每次对话注入大模型提示词。
                </div>

                <!-- 智能体表单 -->
                <div v-if="agentFormOpen" class="form-card">
                  <div class="form-title">{{ agentEditingIndex >= 0 ? '编辑智能体' : '新增智能体' }}</div>
                  <label class="field">
                    <span class="field-label">名称 <em>*</em></span>
                    <input v-model="agentForm.name" class="input" placeholder="如：报表专家" />
                  </label>
                  <label class="field">
                    <span class="field-label">描述</span>
                    <input v-model="agentForm.desc" class="input" placeholder="一句话说明职责" />
                  </label>
                  <label class="field">
                    <span class="field-label">系统提示词 system_prompt</span>
                    <textarea v-model="agentForm.system_prompt" class="textarea" rows="3" placeholder="如：你是报表专家，专注日报/月报生成…"></textarea>
                  </label>
                  <div class="form-actions">
                    <button class="btn btn-ghost" @click="agentFormOpen = false">取消</button>
                    <button class="btn btn-primary" @click="submitAgent">保存</button>
                  </div>
                </div>

                <!-- 智能体列表 -->
                <div v-else class="item-list">
                  <div class="list-header">
                    <span class="list-count">共 {{ agents.length }} 个智能体</span>
                    <button class="btn btn-primary btn-sm" @click="openNewAgent">+ 新增智能体</button>
                  </div>
                  <div v-for="(a, i) in agents" :key="a.id" class="item-card" :class="{ active: selectedAgentId === a.id }">
                    <div class="item-main">
                      <div class="item-title">
                        {{ a.name }}
                        <span v-if="selectedAgentId === a.id" class="badge-active">使用中</span>
                      </div>
                      <div class="item-sub">{{ a.desc || '（无描述）' }}</div>
                      <div v-if="a.system_prompt" class="item-quote">{{ a.system_prompt }}</div>
                    </div>
                    <div class="item-actions">
                      <button v-if="selectedAgentId !== a.id" class="btn btn-primary btn-sm" @click="emit('select-agent', a.id)">使用</button>
                      <button class="btn btn-ghost btn-sm" @click="openEditAgent(i)">编辑</button>
                      <button class="btn btn-danger btn-sm" @click="emit('delete-agent', i)">删除</button>
                    </div>
                  </div>
                </div>
              </div>

              <!-- ============ 规则 Tab ============ -->
              <div v-if="activeTab === 'rules'" class="tab-pane">
                <div class="pane-desc">
                  全局规则会追加进每次生成代码的提示词，作为大模型的硬约束。
                </div>

                <!-- 规则表单 -->
                <div v-if="ruleFormOpen" class="form-card">
                  <div class="form-title">{{ ruleEditingIndex >= 0 ? '编辑规则' : '新增规则' }}</div>
                  <label class="field">
                    <span class="field-label">规则内容 <em>*</em></span>
                    <textarea v-model="ruleForm" class="textarea" rows="3" placeholder="如：所有生成的代码必须使用中文注释"></textarea>
                  </label>
                  <div class="form-actions">
                    <button class="btn btn-ghost" @click="ruleFormOpen = false">取消</button>
                    <button class="btn btn-primary" @click="submitRule">保存</button>
                  </div>
                </div>

                <!-- 规则列表 -->
                <div v-else class="item-list">
                  <div class="list-header">
                    <span class="list-count">共 {{ rules.length }} 条规则</span>
                    <button class="btn btn-primary btn-sm" @click="openNewRule">+ 新增规则</button>
                  </div>
                  <div v-for="(r, i) in rules" :key="r.id" class="rule-card">
                    <span class="rule-index">{{ i + 1 }}</span>
                    <span class="rule-text">{{ r.text }}</span>
                    <div class="item-actions">
                      <button class="btn btn-ghost btn-sm" @click="openEditRule(i)">编辑</button>
                      <button class="btn btn-danger btn-sm" @click="emit('delete-rule', i)">删除</button>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </aside>
        </Transition>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
/* ---- 遮罩与抽屉 ---- */
.settings-overlay {
  position: fixed;
  inset: 0;
  background: rgba(15, 23, 20, 0.45);
  backdrop-filter: blur(2px);
  z-index: 100;
  display: flex;
  justify-content: flex-end;
}
.settings-drawer {
  width: 480px;
  max-width: 92vw;
  height: 100vh;
  background: var(--bg-primary);
  box-shadow: -12px 0 32px rgba(28, 43, 33, 0.15);
  display: flex;
  flex-direction: column;
  animation: fadeIn 0.2s ease;
}
.drawer-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 20px;
  border-bottom: 1px solid var(--border-color);
}
.header-left {
  display: flex;
  align-items: center;
  gap: 10px;
  color: var(--text-primary);
}
.drawer-title {
  font-size: 16px;
  font-weight: 700;
}
.close-btn {
  width: 30px;
  height: 30px;
  border-radius: 8px;
  border: 1px solid var(--border-color);
  background: var(--bg-card);
  color: var(--text-secondary);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: var(--transition);
}
.close-btn:hover {
  background: var(--bg-card-hover);
  color: var(--text-primary);
}

/* ---- Tab 导航 ---- */
.drawer-tabs {
  display: flex;
  gap: 4px;
  padding: 12px 20px 0;
  border-bottom: 1px solid var(--border-color);
}
.tab-btn {
  padding: 8px 16px;
  border: none;
  background: transparent;
  color: var(--text-secondary);
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  border-radius: 8px 8px 0 0;
  position: relative;
  transition: var(--transition);
  display: flex;
  align-items: center;
  gap: 6px;
}
.tab-btn:hover {
  color: var(--text-primary);
  background: var(--bg-card-hover);
}
.tab-btn.active {
  color: var(--accent);
  font-weight: 600;
}
.tab-btn.active::after {
  content: '';
  position: absolute;
  left: 12px;
  right: 12px;
  bottom: -1px;
  height: 2px;
  background: var(--accent);
  border-radius: 2px;
}
.tab-count {
  font-size: 10px;
  padding: 1px 7px;
  border-radius: 8px;
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  color: var(--text-muted);
}
.tab-btn.active .tab-count {
  background: var(--accent-glow);
  border-color: transparent;
  color: var(--accent);
}

/* ---- 内容区 ---- */
.drawer-content {
  flex: 1;
  overflow-y: auto;
  padding: 16px 20px 24px;
}
.pane-desc {
  font-size: 12px;
  color: var(--text-muted);
  line-height: 1.6;
  margin-bottom: 14px;
}

/* ---- 列表 ---- */
.list-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 10px;
}
.list-count {
  font-size: 12px;
  color: var(--text-muted);
}
.item-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.item-card {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  padding: 12px 14px;
  border-radius: var(--radius);
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  transition: var(--transition);
}
.item-card:hover {
  border-color: var(--accent);
  box-shadow: var(--shadow);
}

.item-card.active {
  border-color: var(--accent);
  background: var(--accent-glow);
}

.badge-active {
  display: inline-block;
  font-size: 10px;
  font-weight: 600;
  padding: 1px 8px;
  border-radius: 10px;
  background: var(--accent);
  color: #fff;
  margin-left: 8px;
  vertical-align: middle;
}
.item-main {
  flex: 1;
  min-width: 0;
}
.item-title {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-primary);
}
.item-sub {
  font-size: 12px;
  color: var(--text-muted);
  margin-top: 2px;
  word-break: break-all;
}
.item-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 8px;
}
.tag {
  font-size: 10px;
  padding: 2px 8px;
  border-radius: 10px;
  background: var(--accent-glow);
  color: var(--accent-dim);
}
.tag-muted {
  background: var(--bg-secondary);
  color: var(--text-muted);
  max-width: 200px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.tag-key.ok {
  background: rgba(2, 132, 199, 0.1);
  color: var(--blue);
}
.tag-key.empty {
  background: var(--bg-secondary);
  color: var(--text-muted);
}
.item-quote {
  margin-top: 8px;
  font-size: 11px;
  color: var(--text-secondary);
  background: var(--bg-secondary);
  border-left: 3px solid var(--accent);
  padding: 6px 10px;
  border-radius: 4px;
  line-height: 1.5;
  word-break: break-all;
}
.item-actions {
  display: flex;
  gap: 6px;
  flex-shrink: 0;
}

/* ---- 规则卡片 ---- */
.rule-card {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 14px;
  border-radius: var(--radius);
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  transition: var(--transition);
}
.rule-card:hover {
  border-color: var(--accent);
}
.rule-index {
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: var(--accent-glow);
  color: var(--accent);
  font-size: 11px;
  font-weight: 600;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.rule-text {
  flex: 1;
  font-size: 13px;
  color: var(--text-primary);
  line-height: 1.5;
}

/* ---- 表单 ---- */
.form-card {
  padding: 16px;
  border-radius: var(--radius);
  background: var(--bg-card);
  border: 1px solid var(--accent);
  box-shadow: var(--shadow-lg);
  margin-bottom: 14px;
}
.form-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 14px;
}
.field {
  display: block;
  margin-bottom: 12px;
}
.field-label {
  display: block;
  font-size: 12px;
  color: var(--text-secondary);
  margin-bottom: 6px;
}
.field-label em {
  color: var(--red);
  font-style: normal;
}
.input,
.textarea {
  width: 100%;
  padding: 9px 12px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border-color);
  background: var(--bg-input);
  color: var(--text-primary);
  font-size: 13px;
  font-family: inherit;
  transition: var(--transition);
  resize: vertical;
}
.input:focus,
.textarea:focus {
  outline: none;
  border-color: var(--accent);
  box-shadow: 0 0 0 3px var(--accent-glow);
}
.form-actions {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  margin-top: 14px;
}

/* ---- 按钮 ---- */
.btn {
  padding: 7px 16px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border-color);
  background: var(--bg-card);
  color: var(--text-secondary);
  cursor: pointer;
  font-size: 12px;
  transition: var(--transition);
}
.btn:hover {
  background: var(--bg-card-hover);
  color: var(--text-primary);
}
.btn-sm {
  padding: 5px 12px;
  font-size: 11px;
}
.btn-primary {
  background: var(--accent);
  border-color: var(--accent);
  color: #fff;
}
.btn-primary:hover {
  background: var(--accent-dim);
  color: #fff;
}
.btn-ghost {
  border-color: transparent;
  background: transparent;
}
.btn-danger {
  border-color: transparent;
  color: var(--red);
}
.btn-danger:hover {
  background: rgba(220, 38, 38, 0.08);
  color: var(--red);
}

/* ---- 过渡动画 ---- */
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s ease;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
.slide-right-enter-active,
.slide-right-leave-active {
  transition: transform 0.25s ease;
}
.slide-right-enter-from,
.slide-right-leave-to {
  transform: translateX(100%);
}
</style>
