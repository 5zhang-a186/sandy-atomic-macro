import { ref, computed } from 'vue'

// ---------------------------------------------------------------------------
// 真实后端对接 + 本地配置（联调版）
// 说明：
//  - 模型 / 智能体 / 规则 均可在前端"设置面板"增删改，配置持久化在浏览器 localStorage，
//    发消息时随 /chat 请求带给后端 → 前端配置真实生效（不再是摆设）。
//  - 模型列表兜底：后端未启动时也有预置模型可看、可配，不会空白。
//  - 对话走后端：GET /models，POST /chat（SSE 流式）。技能库由后端启动时自动扫描，前端不再展示。
//  - 请求使用相对路径（/chat 等），由 vite.config.js 代理转发到 127.0.0.1:8000。
// ---------------------------------------------------------------------------

// ---- 预置数据（首次打开时作为种子，之后以 localStorage 为准） ----
const PRESET_MODELS = [
  // 火山方舟：id 需替换为自己账号下的推理接入点；api_key 留空 = 使用 backend/.env 里配好的 key
  { id: 'ep-xxxxxxxxxxxx-xxxxx', name: '火山方舟 DeepSeek', provider: '火山方舟', base_url: 'https://ark.cn-beijing.volces.com/api/v3', api_key: '' },
  { id: 'deepseek-chat', name: 'DeepSeek 官方', provider: 'DeepSeek', base_url: 'https://api.deepseek.com/v1', api_key: '' },
  { id: 'gpt-4o-mini', name: 'OpenAI', provider: 'OpenAI', base_url: 'https://api.openai.com/v1', api_key: '' },
  { id: 'qwen2.5-coder', name: '本地 Ollama', provider: '本地部署', base_url: 'http://127.0.0.1:11434/v1', api_key: '' },
]

const PRESET_AGENTS = [
  { id: 'sandy', name: 'Sandy 智能助手', desc: '全能风电工作流助手', system_prompt: '你是一名风电业务助手，擅长把自然语言需求转换为可运行的 Python 脚本。' },
  { id: 'report', name: '报表专家', desc: '专注日报/月报生成', system_prompt: '你是报表专家，专注日报、月报等数据整理与生成。' },
  { id: 'code', name: '工作流生成器', desc: 'Python工作流自动生成', system_prompt: '你是工作流生成器，负责把流程描述转换为标准 Python 脚本。' },
  { id: 'analyst', name: '数据分析师', desc: '风电场数据分析', system_prompt: '你是数据分析师，擅长风电场的电量、指标等数据分析。' },
  { id: 'ticket', name: '两票助手', desc: '工作票/操作票处理', system_prompt: '你是两票助手，负责工作票、操作票相关流程处理。' },
]

const PRESET_RULES = [
  { text: '所有生成的代码必须使用中文注释' },
  { text: '禁止在代码中硬编码账号、密码、API Key，一律通过环境变量或运行时参数传入' },
]

// ---- localStorage 读写工具（配置持久化） ----
const LS_KEY = 'sandy_frontend_config_v1'

function loadLocalConfig() {
  try {
    const raw = localStorage.getItem(LS_KEY)
    if (!raw) return null
    return JSON.parse(raw)
  } catch {
    return null
  }
}

function saveLocalConfig(cfg) {
  try {
    localStorage.setItem(LS_KEY, JSON.stringify(cfg))
  } catch {
    // localStorage 不可用（如隐私模式）时静默失败，不影响使用
  }
}

// ---- 后端接口封装 ----

// 拉取后端配置的真实模型（backend/.env 生效的那个），用于兜底展示
async function fetchModels() {
  const resp = await fetch('/models')
  if (!resp.ok) throw new Error(`加载模型失败: HTTP ${resp.status}`)
  return resp.json()
}

// 解析一条 SSE 事件文本（"event: xx\ndata: {json}"）
function parseSSEBlock(block) {
  let event = 'message'
  let dataStr = ''
  for (const line of block.split('\n')) {
    if (line.startsWith('event:')) event = line.slice(6).trim()
    else if (line.startsWith('data:')) dataStr += line.slice(5).trim()
  }
  let data = {}
  try {
    data = dataStr ? JSON.parse(dataStr) : {}
  } catch {
    data = { raw: dataStr }
  }
  return { event, data }
}

// 生成唯一 id（时间戳 + 随机后缀）
function genId() {
  return Date.now().toString(36) + Math.random().toString(36).slice(2, 6)
}

export function useChat() {
  // ---- 当前会话的消息与状态 ----
  const messages = ref([])
  const isThinking = ref(false)
  const thinkingSteps = ref([])
  const activeStepIndex = ref(-1)
  const currentStreamingCode = ref('')
  const currentStreamingText = ref('')
  const streamingMessageId = ref(null)

  // ---- 选中的模型 / 智能体（全局，不随会话切换） ----
  const selectedAgent = ref('sandy')
  const selectedModel = ref('')

  // 配置数据（本地持久化）
  const models = ref([])
  const agents = ref([])
  const rules = ref([])

  // 后端连接状态（真实探测，不再写死"已连接"）
  const backendOnline = ref(false)

  // -------------------------------------------------------------------------
  // 会话历史管理（侧边栏展示，持久化到 localStorage）
  // -------------------------------------------------------------------------
  const conversations = ref([]) // [{ id, title, messages: [...], createdAt, updatedAt }]
  const currentConversationId = ref(null)

  // 从 localStorage 加载会话历史
  function loadConversations() {
    try {
      const raw = localStorage.getItem('sandy_conversations_v1')
      if (raw) {
        const data = JSON.parse(raw)
        conversations.value = data.list || []
        currentConversationId.value = data.currentId || null
      }
    } catch {
      // 静默失败
    }
    // 没有任何会话时，自动创建一个
    if (!conversations.value.length) {
      newConversation()
    } else if (!currentConversationId.value) {
      currentConversationId.value = conversations.value[0].id
    }
    // 加载当前会话的消息
    loadCurrentConversation()
  }

  // 持久化会话历史到 localStorage
  function persistConversations() {
    try {
      localStorage.setItem('sandy_conversations_v1', JSON.stringify({
        list: conversations.value,
        currentId: currentConversationId.value,
      }))
    } catch {
      // 静默失败
    }
  }

  // 把当前 messages 写回会话列表（发送消息 / 收到回复后调用）
  function saveCurrentConversation() {
    const idx = conversations.value.findIndex((c) => c.id === currentConversationId.value)
    if (idx === -1) return
    const conv = conversations.value[idx]
    conv.messages = messages.value
    conv.updatedAt = new Date().toISOString()
    // 自动取第一条用户消息作为标题
    const firstUserMsg = messages.value.find((m) => m.role === 'user')
    if (firstUserMsg) {
      conv.title = firstUserMsg.content.slice(0, 30)
    }
    // 按更新时间倒序
    conversations.value.sort((a, b) => new Date(b.updatedAt) - new Date(a.updatedAt))
    persistConversations()
  }

  // 从会话列表加载当前会话的消息
  function loadCurrentConversation() {
    const conv = conversations.value.find((c) => c.id === currentConversationId.value)
    if (conv) {
      messages.value = conv.messages || []
    } else {
      messages.value = []
    }
    thinkingSteps.value = []
    activeStepIndex.value = -1
    isThinking.value = false
    currentStreamingCode.value = ''
    currentStreamingText.value = ''
    streamingMessageId.value = null
  }

  // 新建会话
  function newConversation() {
    const id = genId()
    const now = new Date().toISOString()
    conversations.value.unshift({
      id,
      title: '新对话',
      messages: [],
      createdAt: now,
      updatedAt: now,
    })
    currentConversationId.value = id
    messages.value = []
    thinkingSteps.value = []
    activeStepIndex.value = -1
    isThinking.value = false
    persistConversations()
  }

  // 切换会话
  function switchConversation(id) {
    if (id === currentConversationId.value) return
    // 先保存当前会话
    saveCurrentConversation()
    currentConversationId.value = id
    loadCurrentConversation()
    persistConversations()
  }

  // 删除会话
  function deleteConversation(id) {
    const idx = conversations.value.findIndex((c) => c.id === id)
    if (idx === -1) return
    conversations.value.splice(idx, 1)
    // 如果删的是当前会话，切到第一个（没有就新建）
    if (id === currentConversationId.value) {
      if (conversations.value.length) {
        currentConversationId.value = conversations.value[0].id
        loadCurrentConversation()
      } else {
        newConversation()
      }
    }
    persistConversations()
  }

  // -------------------------------------------------------------------------
  // 初始化：本地配置 + 后端真实数据
  // -------------------------------------------------------------------------
  function initConfig() {
    // 1) 读本地配置（没有则用预置种子）
    const local = loadLocalConfig()
    models.value = (local && local.models && local.models.length ? local.models : PRESET_MODELS).map((m) => ({ ...m }))
    agents.value = (local && local.agents && local.agents.length ? local.agents : PRESET_AGENTS).map((a) => ({ ...a }))
    rules.value = (local && local.rules && local.rules.length ? local.rules : PRESET_RULES)
      .map((r) => typeof r === 'string' ? { text: r } : { ...r })

    // 2) 默认选中第一个模型 / 智能体
    if (!selectedModel.value && models.value.length) selectedModel.value = models.value[0].id
    if (!selectedAgent.value && agents.value.length) selectedAgent.value = agents.value[0].id
  }

  async function initFromBackend() {
    initConfig()
    // 加载会话历史（先于后端探测，保证界面有内容）
    loadConversations()
    // 探测后端：成功则把后端 .env 的真实模型合并进列表（按 id 去重）
    try {
      const backendModels = await fetchModels()
      backendOnline.value = true
      for (const bm of backendModels) {
        if (!models.value.some((m) => m.id === bm.id)) {
          models.value.push({ ...bm, api_key: '' })
        }
      }
      if (backendModels.length) selectedModel.value = backendModels[0].id
    } catch (e) {
      backendOnline.value = false
      console.warn('[useChat] 后端未启动，使用本地预置配置:', e.message)
    }
    // 技能库不再由前端拉取/展示：后端启动时自动扫描 Skills/ 目录（见 backend/skill_loader.py）
  }
  initFromBackend()

  // 持久化当前配置
  function persistConfig() {
    saveLocalConfig({ models: models.value, agents: agents.value, rules: rules.value })
  }

  // -------------------------------------------------------------------------
  // 设置面板 CRUD：模型 / 智能体 / 规则
  // -------------------------------------------------------------------------
  // ---- 模型 ----
  function addModel(m) {
    models.value.push({ ...m, id: m.id || genId() })
    persistConfig()
  }
  function updateModel(index, m) {
    models.value[index] = { ...m }
    persistConfig()
  }
  function deleteModel(index) {
    const removedId = models.value[index]?.id // 记住被删项 id
    models.value.splice(index, 1)
    // 若删除的是当前选中模型，自动改选第一个（避免选中项指向不存在的 id）
    if (removedId && selectedModel.value === removedId) {
      selectedModel.value = models.value[0]?.id || ''
    }
    persistConfig()
  }
  // ---- 智能体 ----
  function addAgent(a) {
    agents.value.push({ ...a, id: a.id || genId() })
    persistConfig()
  }
  function updateAgent(index, a) {
    agents.value[index] = { ...a }
    persistConfig()
  }
  function deleteAgent(index) {
    const removedId = agents.value[index]?.id // 记住被删项 id
    agents.value.splice(index, 1)
    // 若删除的是当前选中智能体，自动改选第一个
    if (removedId && selectedAgent.value === removedId) {
      selectedAgent.value = agents.value[0]?.id || ''
    }
    persistConfig()
  }
  // ---- 规则 ----
  function addRule(text) {
    rules.value.push({ id: genId(), text })
    persistConfig()
  }
  function updateRule(index, text) {
    rules.value[index].text = text
    persistConfig()
  }
  function deleteRule(index) {
    rules.value.splice(index, 1)
    persistConfig()
  }

  // -------------------------------------------------------------------------
  // 交互操作
  // -------------------------------------------------------------------------
  function selectAgent(agentId) {
    selectedAgent.value = agentId
  }

  function selectModel(modelId) {
    selectedModel.value = modelId
  }

  // -------------------------------------------------------------------------
  // 发送消息：调用后端 /chat（SSE 事件流）
  // 事件协议（与 backend/main.py 对齐）：
  //   retrieval → 命中 Skill
  //   reasoning → 思考/解释文本增量（流式展示"模型在想什么"）
  //   delta → 完整文本增量（向后兼容，纯文本回复用）
  //   code_start / code_delta / code_end → 代码块流式（打字机效果）
  //   need_info → 需要补充信息
  //   fix → 校验失败修复中；done → 校验通过交付代码；validation_failed → 修复失败
  //   error → 服务端错误
  // 请求体携带前端配置：选中的模型 / 智能体 / 全部规则 → 后端真实生效。
  // options.params：前端 need_info 表单收集的运行时参数（路径 / 日期 / 收件人等），
  //   回传给后端合并进提示词，实现"大模型提问 → 用户填表 → 带参数重新生成"闭环。
  // options.skillId：锁定使用的 Skill ID（参数补充时传入，避免重新检索导致串台）。
  // -------------------------------------------------------------------------
  async function sendMessage(content, options = {}) {
    const params = options.params || {} // 已填写的运行时参数（need_info 表单回传）
    const skillId = options.skillId || null // 锁定的 Skill ID（参数补充场景）
    if (!content.trim() || isThinking.value) return

    // 1. 追加用户消息（继续生成时不重复追加，复用已展示的用户气泡）
    if (!options.noAppendUser) {
      const userMsg = {
        id: Date.now().toString(),
        role: 'user',
        content,
        timestamp: new Date(),
      }
      messages.value.push(userMsg)
    }

    // 2. 重置流式状态
    isThinking.value = true
    thinkingSteps.value = []
    activeStepIndex.value = -1
    currentStreamingCode.value = ''
    currentStreamingText.value = ''

    // 3. 创建助手消息占位（内容随 SSE 事件逐步填充）
    //    继续生成时复用上一条助手消息（options.messageId），保持对话连贯。
    const assistantMsgId = options.messageId || (Date.now() + 1).toString()
    streamingMessageId.value = assistantMsgId
    let assistantMsg = messages.value.find((m) => m.id === assistantMsgId)
    if (!assistantMsg) {
      assistantMsg = {
        id: assistantMsgId,
        role: 'assistant',
        content: '',        // 完整文本（纯文本回复时用）
        code: '',           // 代码内容（流式累积，done 时也用这个字段交付最终代码）
        thinkingText: '',   // 思考过程文本（流式累积，用于展开查看）
        scenarioId: null,
        skillName: null,
        savedPath: null,
        timestamp: new Date(),
        actions: ['copy'],
      }
      messages.value.push(assistantMsg)
    } else {
      // 复用旧消息：清空旧的待填表单与代码，避免残留
      assistantMsg.content = ''
      assistantMsg.code = ''
      assistantMsg.thinkingText = ''
      assistantMsg.needInfo = null
      assistantMsg.savedPath = null
    }

    // 工具：更新助手消息字段
    const patchAssistant = (patch) => {
      const idx = messages.value.findIndex((m) => m.id === assistantMsgId)
      if (idx !== -1) Object.assign(messages.value[idx], patch)
    }
    // 工具：按 index 更新思考步骤（后端 step 事件驱动，动态推进）
    // 步骤结构：{ index, title, detail, status }  status: running | done | waiting
    const setStep = ({ index, title, detail, status }) => {
      const idx = index - 1 // 转 0-based
      if (idx < 0) return
      // 如果步骤还不存在，先补齐
      while (thinkingSteps.value.length <= idx) {
        thinkingSteps.value.push({
          index: thinkingSteps.value.length + 1,
          title: '',
          detail: '',
          status: 'pending',
        })
      }
      const step = thinkingSteps.value[idx]
      if (title !== undefined) step.title = title
      if (detail !== undefined) step.detail = detail
      if (status !== undefined) step.status = status
      // 同步当前激活步骤索引（第一个非 done 且非 pending 的步骤）
      const activeIdx = thinkingSteps.value.findIndex(
        (s) => s.status === 'running' || s.status === 'waiting' || s.status === 'error'
      )
      activeStepIndex.value = activeIdx === -1 ? thinkingSteps.value.length - 1 : activeIdx
    }

    // 工具：追加一个思考步骤（旧逻辑，作为后备兼容）
    const pushStep = (text) => {
      const i = thinkingSteps.value.length
      thinkingSteps.value.push({
        index: i + 1,
        title: text,
        detail: '',
        status: 'running',
      })
      activeStepIndex.value = i
      // 立即置为 done（旧逻辑瞬间完成）
      thinkingSteps.value[i].status = 'done'
    }

    let requestController = null
    let requestTimer = null
    try {
      // 4. 请求后端 /chat：携带前端设置面板的配置 + 运行时参数
      const history = messages.value
        .filter((m) => m.id !== assistantMsgId && (m.role === 'user' || m.role === 'assistant'))
        .slice(0, -1)
        .slice(-8)
        .map((m) => ({ role: m.role, content: (m.content || (m.code ? '[上一轮生成了代码]' : '')).slice(0, 6000) }))
      requestController = new AbortController()
      const resetRequestTimer = () => {
        if (requestTimer) window.clearTimeout(requestTimer)
        requestTimer = window.setTimeout(() => requestController.abort(), 150000)
      }
      resetRequestTimer()
      const resp = await fetch('/chat', {
        method: 'POST',
        signal: requestController.signal,
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_input: content,
          conversation_id: currentConversationId.value,
          history,
          params, // need_info 表单回传的运行时参数（缺省 {}）
          skill_id: skillId, // 锁定的 Skill ID（参数补充时传入，避免串台）
          // 模型与提示词由后端统一管理，避免浏览器旧配置影响稳定性。
          model: null,
          agent: null,
          // 全局规则列表
          rules: rules.value.map((r) => r.text).filter(Boolean),
        }),
      })
      if (!resp.ok || !resp.body) {
        throw new Error(`HTTP ${resp.status}，请确认后端已启动（uvicorn backend.main:app --port 8000）`)
      }

      // 5. 流式读取并解析 SSE
      const reader = resp.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''
      let fullText = ''
      let gotCode = false

      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        resetRequestTimer()
        buffer += decoder.decode(value, { stream: true })

        // 按空行分割完整事件块
        let sep
        while ((sep = buffer.indexOf('\n\n')) !== -1) {
          const block = buffer.slice(0, sep)
          buffer = buffer.slice(sep + 2)
          if (!block.trim()) continue

          const { event, data } = parseSSEBlock(block)
          switch (event) {
            case 'retrieval': {
              // 检索命中：记录 Skill，并输出到思考步骤
              const name = data.skill_name || data.skill_id || ''
              patchAssistant({ scenarioId: data.skill_id || null, skillName: name || null })
              // 注意：step 事件会由后端推送，这里不再手动 pushStep
              break
            }
            case 'step': {
              // 思考步骤推进：由后端控制，支持 running/done/waiting 等状态
              setStep({
                index: data.index,
                title: data.title,
                detail: data.detail,
                status: data.status,
              })
              break
            }
            case 'reasoning': {
              // 思考/解释文本增量：累积到 thinkingText，供展开查看
              const prev = messages.value.find((m) => m.id === assistantMsgId)
              if (prev) {
                prev.thinkingText += data.text || ''
              }
              break
            }
            case 'delta': {
              // 生成文本增量：流式累加到助手消息（纯文本回复用，向后兼容）
              fullText += data.text || ''
              patchAssistant({ content: fullText })
              currentStreamingText.value = fullText
              break
            }
            case 'code_start': {
              // 代码块开始：重置 code 累积状态（以 code_delta 流式填充）
              const prev = messages.value.find((m) => m.id === assistantMsgId)
              if (prev) {
                prev.code = ''
              }
              currentStreamingCode.value = ''
              pushStep('开始生成代码…')
              break
            }
            case 'code_delta': {
              // 代码内容增量：打字机效果，实时显示
              const prev = messages.value.find((m) => m.id === assistantMsgId)
              if (prev) {
                prev.code += data.text || ''
              }
              currentStreamingCode.value += data.text || ''
              break
            }
            case 'code_end': {
              // 代码块结束（思考步骤由后端 step 事件推进，这里不再手动 pushStep）
              break
            }
            case 'need_info': {
              // 大模型要求补充运行时信息（无代码）
              // 后端同时下发结构化字段列表 fields：前端据此渲染"每项一个输入框"，
              // 用户填写提交后通过 continueWithParams 把参数回传重新生成。
              patchAssistant({
                content: data.text || '需要补充运行时信息后重试。',
                needInfo: {
                  fields: Array.isArray(data.fields) ? data.fields : [],
                  skillId: data.skill_id || null,
                },
              })
              // 步骤状态由后端 step 事件控制，这里不再手动 pushStep
              break
            }
            case 'fix': {
              // 校验失败 → 修复循环（后端 step 事件已展示友好文案，这里只做内部逻辑，不暴露技术错误给用户）
              // fix 事件保留用于内部状态跟踪，但不直接向用户展示错误详情
              break
            }
            case 'done': {
              // 校验通过，交付代码
              gotCode = true
              patchAssistant({
                code: data.code || '',
                skillName: data.skill_name || null,
                savedPath: data.saved_path || null,
                content: data.text || fullText,
                timing: data.timing || null,
                responseMode: data.response_mode || null,
              })
              currentStreamingCode.value = data.code || ''
              // 步骤状态由后端 step 事件控制，这里不再手动 pushStep
              break
            }
            case 'validation_failed': {
              // 修复重试用尽 → 显示友好文案（不暴露技术错误）
              const friendlyMsg = data.message || '代码生成失败，请检查需求描述或原子宏覆盖范围。'
              patchAssistant({ content: friendlyMsg })
              break
            }
            case 'error': {
              // 服务端错误（如未匹配到 Skill）
              patchAssistant({ content: `⚠️ ${data.message || '服务端错误'}`, timing: data.timing || null })
              pushStep('处理失败。')
              break
            }
            case 'timing': {
              patchAssistant({ timing: data })
              break
            }
            case 'notice': {
              patchAssistant({ notice: data.message || '' })
              break
            }
            default:
              break
          }
        }
      }

      // 流结束但始终没有代码 → 说明是纯文本/补充信息回复
      if (!gotCode && !messages.value.find((m) => m.id === assistantMsgId)?.content) {
        patchAssistant({ content: fullText || '（后端未返回内容）' })
      }
    } catch (e) {
      // 网络 / 后端未启动
      const message = e.name === 'AbortError'
        ? '连续 150 秒没有收到服务响应，已停止等待。请检查模型服务状态。'
        : `❌ 请求失败：${e.message}`
      patchAssistant({ content: message })
      pushStep('连接后端失败。')
    } finally {
      if (requestTimer) window.clearTimeout(requestTimer)
      isThinking.value = false
      streamingMessageId.value = null
      currentStreamingCode.value = ''
      currentStreamingText.value = ''
      // 保存当前会话到历史记录
      saveCurrentConversation()
    }
  }

  // -------------------------------------------------------------------------
  // 其他工具方法
  // -------------------------------------------------------------------------
  // need_info 表单提交：把用户填写的运行时参数回传后端，复用原消息继续生成
  function continueWithParams(messageId, params) {
    if (!messageId || isThinking.value) return
    // 找到上一条用户消息作为重新生成的输入
    const idx = messages.value.findIndex((m) => m.id === messageId)
    if (idx === -1) return
    const assistantMsg = messages.value[idx]
    // 向前找最近一条用户消息文本
    let userText = ''
    for (let i = idx - 1; i >= 0; i--) {
      if (messages.value[i].role === 'user') {
        userText = messages.value[i].content
        break
      }
    }
    if (!userText) return
    // 锁定当前 Skill ID，避免重新检索导致串台
    const lockedSkillId = assistantMsg.needInfo?.skillId || assistantMsg.scenarioId || null
    // 复用该助手消息（清空旧内容），带上 params + skill_id 重新生成
    sendMessage(userText, { params, messageId, noAppendUser: true, skillId: lockedSkillId })
  }

  function clearMessages() {
    messages.value = []
    thinkingSteps.value = []
    activeStepIndex.value = -1
    isThinking.value = false
    currentStreamingCode.value = ''
    currentStreamingText.value = ''
    // 清空后同步保存到会话历史
    saveCurrentConversation()
  }

  function copyCode(code) {
    navigator.clipboard.writeText(code)
  }

  const hasMessages = computed(() => messages.value.length > 0)

  // 当前流式生成中的思考文本（供 ThinkingProcess 组件展示）
  const currentThinkingText = computed(() => {
    if (!streamingMessageId.value) return ''
    const msg = messages.value.find((m) => m.id === streamingMessageId.value)
    return msg?.thinkingText || ''
  })

  return {
    messages,
    isThinking,
    thinkingSteps,
    activeStepIndex,
    currentStreamingCode,
    currentStreamingText,
    streamingMessageId,
    currentThinkingText,
    selectedAgent,
    selectedModel,
    agents,
    models,
    rules,
    backendOnline,
    hasMessages,
    // 会话历史
    conversations,
    currentConversationId,
    newConversation,
    switchConversation,
    deleteConversation,
    sendMessage,
    continueWithParams,
    clearMessages,
    selectAgent,
    selectModel,
    copyCode,
    // 设置面板 CRUD
    addModel,
    updateModel,
    deleteModel,
    addAgent,
    updateAgent,
    deleteAgent,
    addRule,
    updateRule,
    deleteRule,
  }
}
