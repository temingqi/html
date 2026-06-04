import type { DashboardData } from './types'

const CHART_INTERVAL_MINUTES = 20
const CHART_POINTS = 6

interface SnapshotSeed {
  melt: number
  gas: number
  exhaust: number
  currents: number[]
  curveA: number[]
  curveB: number[]
  curveC: number[]
}

const snapshotSeeds: SnapshotSeed[] = [
  {
    melt: 738.82,
    gas: 850.95,
    exhaust: 565.46,
    currents: [4000, 2000, 2000, 2000],
    curveA: [704, 711, 718, 721, 726, 744],
    curveB: [724, 681, 642, 604, 593, 569],
    curveC: [704, 706, 708, 711, 713, 712],
  },
  {
    melt: 730,
    gas: 1050,
    exhaust: 700,
    currents: [4012, 1996, 2003, 1998],
    curveA: [709, 716, 721, 724, 732, 741],
    curveB: [728, 690, 655, 619, 601, 576],
    curveC: [707, 708, 710, 713, 715, 713],
  },
  {
    melt: 744.38,
    gas: 936.2,
    exhaust: 612.5,
    currents: [3992, 2004, 1999, 2006],
    curveA: [713, 719, 724, 729, 739, 752],
    curveB: [716, 674, 641, 612, 588, 571],
    curveC: [710, 711, 712, 714, 716, 715],
  },
  {
    melt: 735.64,
    gas: 912.74,
    exhaust: 583.16,
    currents: [4006, 2001, 2008, 1994],
    curveA: [706, 712, 720, 725, 733, 747],
    curveB: [721, 683, 651, 625, 604, 581],
    curveC: [706, 707, 709, 712, 714, 713],
  },
]

export function getDemoSnapshot(): DashboardData {
  const now = new Date()
  const seedIndex = Math.floor(Date.now() / 2400) % snapshotSeeds.length
  const seed = snapshotSeeds[seedIndex]
  const labels = buildRollingLabels(now)
  const timestamp = formatTimestamp(now)

  return {
    timestamp,
    systemStatus: '自动运行',
    temperatures: [
      { name: '熔炼温度', value: seed.melt, unit: '℃', level: 'warning' },
      { name: '炉气温度', value: seed.gas, unit: '℃', level: 'normal' },
      { name: '排气温度', value: seed.exhaust, unit: '℃', level: 'cool' },
      { name: '保温温度', value: seed.melt - 8.8, unit: '℃', level: 'warning' },
      { name: '炉膛温度', value: seed.gas + 18.3, unit: '℃', level: 'normal' },
      { name: '排烟温度', value: seed.exhaust + 5.2, unit: '℃', level: 'cool' },
    ],
    motorCurrents: [
      { name: '保持马达电流', value: seed.currents[0], unit: 'A' },
      { name: '熔化1号马达电流', value: seed.currents[1], unit: 'A' },
      { name: '熔化2号马达电流', value: seed.currents[2], unit: 'A' },
      { name: '通道马达电流', value: seed.currents[3], unit: 'A' },
    ],
    controlActuals: [
      { name: '保持马达电流', value: seed.currents[0] },
      { name: '熔化1号马达电流', value: seed.currents[1] },
      { name: '熔化2号马达电流', value: seed.currents[2] },
      { name: '通道马达电流', value: seed.currents[3] },
    ],
    controlSuggestions: [
      { name: '保持马达电流', value: 4000 },
      { name: '熔化1号马达电流', value: 2000 },
      { name: '熔化2号马达电流', value: 2000 },
      { name: '通道马达电流', value: 2000 },
    ],
    charts: [
      {
        title: '铝液温度',
        max: Math.max(...seed.curveA),
        min: Math.min(...seed.curveA),
        labels,
        values: seed.curveA,
      },
      {
        title: '炉气温度',
        max: Math.max(...seed.curveB),
        min: Math.min(...seed.curveB),
        labels,
        values: seed.curveB,
      },
      {
        title: '排气温度',
        max: Math.max(...seed.curveC),
        min: Math.min(...seed.curveC),
        labels,
        values: seed.curveC,
      },
    ],
  }
}

function buildRollingLabels(now: Date): string[] {
  const labels: string[] = []

  for (let index = CHART_POINTS - 1; index >= 0; index -= 1) {
    const point = new Date(now)
    point.setMinutes(point.getMinutes() - CHART_INTERVAL_MINUTES * index, 0, 0)
    labels.push(formatClock(point))
  }

  return labels
}

function formatClock(value: Date): string {
  return `${pad(value.getHours())}:${pad(value.getMinutes())}`
}

function formatTimestamp(value: Date): string {
  return `${value.getFullYear()}-${pad(value.getMonth() + 1)}-${pad(value.getDate())} ${pad(value.getHours())}:${pad(value.getMinutes())}:${pad(value.getSeconds())}`
}

function pad(value: number): string {
  return String(value).padStart(2, '0')
}
