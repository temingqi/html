export interface TrendChart {
  title: string
  max: number
  min: number
  labels: string[]
  values: number[]
}

export interface Metric {
  name: string
  value: number
  unit?: string
  level?: 'warning' | 'normal' | 'cool'
}

export interface DashboardData {
  timestamp: string
  systemStatus: string
  temperatures: Metric[]
  motorCurrents: Metric[]
  controlActuals: Metric[]
  controlSuggestions: Metric[]
  charts: TrendChart[]
}
