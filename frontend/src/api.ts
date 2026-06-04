import { getDemoSnapshot } from './demoData'
import type { DashboardData } from './types'

const isStaticDemo = import.meta.env.VITE_STATIC_DEMO === 'true'

export async function login(username: string, password: string): Promise<void> {
  if (isStaticDemo) {
    if (username.trim() === 'admin' && password === 'admin123') return
    throw new Error('用户名或密码错误')
  }

  const response = await fetch('/api/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username, password }),
  })

  if (!response.ok) {
    throw new Error('用户名或密码错误')
  }
}

export async function fetchDashboard(): Promise<DashboardData> {
  if (isStaticDemo) {
    return getDemoSnapshot()
  }

  const response = await fetch('/api/dashboard')
  if (!response.ok) {
    throw new Error('无法读取控制系统数据')
  }

  return response.json()
}

export async function askAssistant(message: string): Promise<string> {
  const response = await fetch('/api/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message }),
  })

  const payload = (await response.json()) as { answer?: string; message?: string }
  if (!response.ok || !payload.answer) {
    throw new Error(payload.message ?? '问答服务暂时不可用')
  }

  return payload.answer
}
