<template>
  <div class="welcome-screen">
    <div class="welcome-content">
      <!-- 大标题 -->
      <div class="welcome-greeting">
        <div class="welcome-icon">
          <svg viewBox="0 0 24 24" width="56" height="56" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
            <path d="M9.59 4.59A2 2 0 1 1 11 8H2"/>
            <path d="M12.59 19.41A2 2 0 1 0 14 16H2"/>
            <path d="M17.73 7.73A2.5 2.5 0 1 1 19.5 12H2"/>
          </svg>
        </div>
        <h1 class="welcome-title">
          你好，我是 <span class="gradient-text">Sandy</span>
        </h1>
        <p class="welcome-subtitle">
          风电业务问答与 RPA 代码助手
        </p>
        <p class="welcome-desc">
          可以咨询业务规则、了解处理流程，<br/>
          也可以让系统使用固定原子宏组装完整 Python 代码
        </p>
      </div>

      <!-- 能力卡片 -->
      <div class="feature-cards">
        <div class="feature-card">
          <div class="feature-info">
            <span class="feature-name">业务问答</span>
            <span class="feature-desc">结合手册和案例回答问题</span>
          </div>
        </div>
        <div class="feature-card">
          <div class="feature-info">
            <span class="feature-name">代码生成</span>
            <span class="feature-desc">固定原子宏组装完整代码</span>
          </div>
        </div>
      </div>

    </div>
  </div>
</template>

<style scoped>
.welcome-screen {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 100%;
  padding: 40px 20px;
}

.welcome-content {
  max-width: 720px;
  width: 100%;
  text-align: center;
}

.welcome-icon {
  display: flex;
  justify-content: center;
  color: var(--accent);
  margin-bottom: 16px;
  animation: pulse 3s infinite;
}

.welcome-title {
  font-size: 36px;
  font-weight: 700;
  margin-bottom: 8px;
  line-height: 1.3;
}

.gradient-text {
  background: linear-gradient(135deg, var(--accent) 0%, var(--blue) 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.welcome-subtitle {
  font-size: 16px;
  color: var(--text-secondary);
  margin-bottom: 8px;
}

.welcome-desc {
  font-size: 14px;
  color: var(--text-muted);
  line-height: 1.6;
}

/* 能力卡片 */
.feature-cards {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 10px;
  margin: 32px 0 24px;
}

.feature-card {
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: var(--radius);
  padding: 14px 12px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  transition: var(--transition);
  box-shadow: var(--shadow);
}

.feature-card:hover {
  background: var(--bg-card-hover);
  border-color: var(--accent);
  transform: translateY(-2px);
}

.feature-info {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.feature-name {
  font-size: 13px;
  font-weight: 600;
}

.feature-desc {
  font-size: 10px;
  color: var(--text-muted);
}

@media (max-width: 600px) {
  .feature-cards {
    grid-template-columns: 1fr;
  }
}
</style>
