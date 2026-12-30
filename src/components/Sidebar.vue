<script setup>
/**
 * Sidebar.vue —— 左侧边栏（会话历史）
 *
 * 布局：
 *   - 顶部：Logo + 新建会话按钮 + 设置按钮 + 折叠按钮
 *   - 中间：会话历史列表（点击切换，悬停显示删除按钮）
 *   - 底部：后端连接状态 + 版本号
 *
 * 模型 / 智能体选择已移至设置面板（SettingsPanel.vue）。
 */
import { computed } from 'vue'

const props = defineProps({
  collapsed: Boolean,
  conversations: Array,       // 会话列表 [{ id, title, updatedAt, messages }]
  currentConversationId: String, // 当前选中的会话 ID
  backendOnline: Boolean,     // 后端连接状态
})

const emit = defineEmits([
  'toggle-sidebar',
  'new-conversation',
  'switch-conversation',
  'delete-conversation',
])

// 格式化时间：今天的显示 HH:mm，昨天的显示"昨天"，更早显示 MM-DD
function formatTime(isoStr) {
  if (!isoStr) return ''
  const d = new Date(isoStr)
  const now = new Date()
  const today = new Date(now.getFullYear(), now.getMonth(), now.getDate())
  const msgDay = new Date(d.getFullYear(), d.getMonth(), d.getDate())
  const diffDays = Math.floor((today - msgDay) / 86400000)
  if (diffDays === 0) {
    return d.getHours().toString().padStart(2, '0') + ':' + d.getMinutes().toString().padStart(2, '0')
  } else if (diffDays === 1) {
    return '昨天'
  } else if (diffDays < 7) {
    const weekdays = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']
    return weekdays[d.getDay()]
  } else {
    return (d.getMonth() + 1) + '-' + d.getDate().toString().padStart(2, '0')
  }
}

// 取会话预览文本（最后一条消息的摘要）
function previewText(conv) {
  const msgs = conv.messages || []
  if (!msgs.length) return '暂无消息'
  const last = msgs[msgs.length - 1]
  const text = last.content || last.code || ''
  return text.slice(0, 40).replace(/\n/g, ' ')
}

const sortedConversations = computed(() => {
  return [...props.conversations].sort((a, b) => new Date(b.updatedAt) - new Date(a.updatedAt))
})
</script>

<template>
  <aside class="sidebar" :class="{ collapsed }">
    <!-- 头部 -->
    <div class="sidebar-header">
      <div class="logo-section">
        <span class="logo-icon">
          <svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M9.59 4.59A2 2 0 1 1 11 8H2"/>
            <path d="M12.59 19.41A2 2 0 1 0 14 16H2"/>
            <path d="M17.73 7.73A2.5 2.5 0 1 1 19.5 12H2"/>
          </svg>
        </span>
        <span class="logo-text" v-show="!collapsed">Sandy</span>
      </div>
      <div class="header-actions">
        <button class="icon-btn" @click="emit('new-conversation')" title="新建对话">
          <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M12 5v14M5 12h14"/>
          </svg>
        </button>
        <button class="icon-btn" @click="emit('toggle-sidebar')" :title="collapsed ? '展开' : '收起'">
          <svg :class="{ flipped: collapsed }" viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
            <path d="M15 18l-6-6 6-6"/>
          </svg>
        </button>
      </div>
    </div>

    <!-- 会话列表 -->
    <div class="sidebar-content" v-show="!collapsed">
      <div class="section-header">
        <span class="section-label">对话记录</span>
        <span class="section-count">{{ conversations.length }}</span>
      </div>

      <div class="conv-list">
        <div
          v-for="conv in sortedConversations"
          :key="conv.id"
          class="conv-item"
          :class="{ active: currentConversationId === conv.id }"
          @click="emit('switch-conversation', conv.id)"
        >
          <div class="conv-icon">
            <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>
            </svg>
          </div>
          <div class="conv-main">
            <div class="conv-title-row">
              <span class="conv-title">{{ conv.title || '新对话' }}</span>
              <span class="conv-time">{{ formatTime(conv.updatedAt) }}</span>
            </div>
            <div class="conv-preview">{{ previewText(conv) }}</div>
          </div>
          <button
            class="conv-delete"
            title="删除对话"
            @click.stop="emit('delete-conversation', conv.id)"
          >
            <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <polyline points="3 6 5 6 21 6"/>
              <path d="M19 6l-2 14a2 2 0 0 1-2 2H9a2 2 0 0 1-2-2L5 6"/>
              <path d="M10 11v6M14 11v6"/>
              <path d="M9 6V4a2 2 0 0 1 2-2h2a2 2 0 0 1 2 2v2"/>
            </svg>
          </button>
        </div>
      </div>
    </div>

    <!-- 折叠态：只显示图标按钮 -->
    <div class="sidebar-collapsed-icons" v-show="collapsed">
      <button class="icon-btn-lg" @click="emit('new-conversation')" title="新建对话">
        <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M12 5v14M5 12h14"/>
        </svg>
      </button>
    </div>

    <!-- 底部状态 -->
    <div class="sidebar-footer" v-show="!collapsed">
      <div class="status-indicator" :class="{ offline: !backendOnline }">
        <span class="status-dot"></span>
        <span class="status-text">{{ backendOnline ? '已连接 · 后端在线' : '后端未连接 · 请启动 uvicorn' }}</span>
      </div>
      <div class="footer-info">
        <span>Sandy v2.2.0</span>
      </div>
    </div>
  </aside>
</template>

<style scoped>
.sidebar {
  width: 280px;
  min-width: 280px;
  height: 100vh;
  background: var(--bg-secondary);
  border-right: 1px solid var(--border-color);
  display: flex;
  flex-direction: column;
  transition: width 0.25s ease, min-width 0.25s ease;
  overflow: hidden;
  z-index: 10;
}

.sidebar.collapsed {
  width: 56px;
  min-width: 56px;
}

.sidebar.collapsed .sidebar-header {
  justify-content: center;
  padding: 14px 0;
}

.sidebar.collapsed .logo-section,
.sidebar.collapsed .header-actions .icon-btn:first-child {
  display: none;
}

/* ---- 头部 ---- */
.sidebar-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 12px;
  border-bottom: 1px solid var(--border-color);
}

.logo-section {
  display: flex;
  align-items: center;
  gap: 8px;
}

.logo-icon {
  display: flex;
  align-items: center;
  color: var(--accent);
}

.logo-text {
  font-size: 18px;
  font-weight: 700;
  background: linear-gradient(135deg, var(--accent), var(--blue));
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 4px;
}

.icon-btn {
  width: 28px;
  height: 28px;
  border-radius: 6px;
  border: 1px solid var(--border-color);
  background: var(--bg-card);
  color: var(--text-secondary);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: var(--transition);
}

.icon-btn:hover {
  background: var(--bg-card-hover);
  color: var(--accent);
  border-color: var(--accent-dim);
}

.icon-btn svg.flipped {
  transform: rotate(180deg);
}

/* ---- 内容区 ---- */
.sidebar-content {
  flex: 1;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
}

.section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 16px 8px;
}

.section-label {
  font-size: 11px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  color: var(--text-muted);
}

.section-count {
  font-size: 11px;
  color: var(--text-muted);
  background: var(--bg-card);
  padding: 1px 8px;
  border-radius: 10px;
  border: 1px solid var(--border-color);
}

/* ---- 会话列表 ---- */
.conv-list {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 0 8px 16px;
}

.conv-item {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 10px 10px;
  border-radius: var(--radius-sm);
  cursor: pointer;
  transition: var(--transition);
  position: relative;
}

.conv-item:hover {
  background: var(--bg-card);
}

.conv-item.active {
  background: var(--accent-glow);
}

.conv-item.active .conv-title {
  color: var(--accent-dim);
  font-weight: 600;
}

.conv-icon {
  width: 28px;
  height: 28px;
  border-radius: 6px;
  background: var(--bg-card);
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-secondary);
  flex-shrink: 0;
  border: 1px solid var(--border-color);
}

.conv-item.active .conv-icon {
  background: #fff;
  border-color: var(--accent-dim);
  color: var(--accent);
}

.conv-main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.conv-title-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.conv-title {
  font-size: 13px;
  font-weight: 500;
  color: var(--text-primary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.conv-time {
  font-size: 10px;
  color: var(--text-muted);
  flex-shrink: 0;
}

.conv-preview {
  font-size: 11px;
  color: var(--text-muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  line-height: 1.4;
}

.conv-delete {
  position: absolute;
  right: 8px;
  top: 50%;
  transform: translateY(-50%);
  width: 24px;
  height: 24px;
  border-radius: 4px;
  border: none;
  background: transparent;
  color: var(--text-muted);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  opacity: 0;
  transition: var(--transition);
}

.conv-item:hover .conv-delete {
  opacity: 1;
}

.conv-delete:hover {
  background: rgba(220, 38, 38, 0.1);
  color: var(--red);
}

/* ---- 折叠态图标 ---- */
.sidebar-collapsed-icons {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  padding-top: 12px;
}

.icon-btn-lg {
  width: 36px;
  height: 36px;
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

.icon-btn-lg:hover {
  background: var(--bg-card-hover);
  color: var(--accent);
  border-color: var(--accent-dim);
}

/* ---- 底部 ---- */
.sidebar-footer {
  padding: 12px 16px;
  border-top: 1px solid var(--border-color);
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.status-indicator {
  display: flex;
  align-items: center;
  gap: 8px;
}

.status-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--accent);
  box-shadow: 0 0 6px var(--accent);
  animation: pulse 2s infinite;
}

.status-indicator.offline .status-dot {
  background: var(--red);
  box-shadow: 0 0 6px var(--red);
  animation: none;
}

.status-indicator.offline .status-text {
  color: var(--red);
}

.status-text {
  font-size: 11px;
  color: var(--text-muted);
}

.footer-info {
  font-size: 10px;
  color: var(--text-muted);
  opacity: 0.6;
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.5; }
}
</style>
