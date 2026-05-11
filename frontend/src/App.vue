<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { fetchDashboard, login } from './api'
import TrendPanel from './TrendPanel.vue'
import type { DashboardData, Metric } from './types'

const username = ref('admin')
const password = ref('admin123')
const loginError = ref('')
const isLoading = ref(false)
const isAuthenticated = ref(localStorage.getItem('furnace-auth') === '1')
const dashboard = ref<DashboardData | null>(null)
let timer: number | undefined

const topTemperatures = computed(() => dashboard.value?.temperatures.slice(0, 3) ?? [])
const bottomTemperatures = computed(() => dashboard.value?.temperatures.slice(3, 6) ?? [])

async function submitLogin() {
  loginError.value = ''
  isLoading.value = true

  try {
    await login(username.value, password.value)
    localStorage.setItem('furnace-auth', '1')
    isAuthenticated.value = true
    await loadDashboard()
    startPolling()
  } catch (error) {
    loginError.value = error instanceof Error ? error.message : '登录失败'
  } finally {
    isLoading.value = false
  }
}

async function loadDashboard() {
  dashboard.value = await fetchDashboard()
}

function startPolling() {
  window.clearInterval(timer)
  timer = window.setInterval(loadDashboard, 2400)
}

function formatMetric(metric: Metric) {
  return Number.isInteger(metric.value) ? metric.value.toFixed(0) : metric.value.toFixed(2)
}

onMounted(async () => {
  if (!isAuthenticated.value) return
  await loadDashboard()
  startPolling()
})

onUnmounted(() => {
  window.clearInterval(timer)
})
</script>

<template>
  <main class="app-shell">
    <section v-if="!isAuthenticated" class="login-screen">
      <div class="login-panel">
        <div class="login-title">
          <span>ALUMINUM FURNACE</span>
          <h1>熔炼炉智能控制系统</h1>
        </div>
        <form class="login-form" @submit.prevent="submitLogin">
          <label>
            <span>账号</span>
            <input v-model="username" autocomplete="username" />
          </label>
          <label>
            <span>密码</span>
            <input v-model="password" autocomplete="current-password" type="password" />
          </label>
          <p v-if="loginError" class="login-error">{{ loginError }}</p>
          <button :disabled="isLoading" type="submit">
            {{ isLoading ? '接入中...' : '进入系统' }}
          </button>
        </form>
      </div>
    </section>

    <section v-else class="dashboard-screen">
      <header class="dashboard-header">
        <div class="title-rail"></div>
        <h1>熔炼炉智能控制系统</h1>
        <span>{{ dashboard?.systemStatus ?? '加载中' }}</span>
      </header>

      <template v-if="dashboard">
        <aside class="left-column">
          <TrendPanel v-for="chart in dashboard.charts" :key="chart.title" :chart="chart" />
        </aside>

        <section class="center-stage">
          <div class="furnace-frame">
            <img src="/assets/furnace.png" alt="铝熔炼炉设备" />
          </div>
          <div class="metric-group">
            <p>温度实际值：</p>
            <div class="metric-row">
              <article
                v-for="metric in topTemperatures"
                :key="metric.name"
                class="metric-card"
                :class="metric.level"
              >
                <strong>{{ formatMetric(metric) }}</strong>
                <span>{{ metric.name }}</span>
              </article>
            </div>
          </div>
          <div class="metric-group">
            <p>温度设定值：</p>
            <div class="metric-row">
              <article
                v-for="metric in bottomTemperatures"
                :key="metric.name"
                class="metric-card"
                :class="metric.level"
              >
                <strong>{{ formatMetric(metric) }}</strong>
                <span>{{ metric.name }}</span>
              </article>
            </div>
          </div>
        </section>

        <aside class="right-column">
          <section class="control-section">
            <h2>控制变量实际值</h2>
            <div class="control-grid">
              <article v-for="metric in dashboard.controlActuals" :key="metric.name" class="control-card">
                <span>{{ metric.name }}</span>
                <strong>{{ formatMetric(metric) }}</strong>
              </article>
            </div>
          </section>
          <section class="control-section">
            <h2>控制变量建议值</h2>
            <div class="control-grid">
              <article v-for="metric in dashboard.controlSuggestions" :key="metric.name" class="control-card">
                <span>{{ metric.name }}</span>
                <strong>{{ formatMetric(metric) }}</strong>
              </article>
            </div>
          </section>
        </aside>

        <footer class="dashboard-footer">{{ dashboard.timestamp }}</footer>
      </template>
    </section>
  </main>
</template>
