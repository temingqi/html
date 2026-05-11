import type { DashboardData } from './types'

const labels = ['20:25', '20:45', '21:05', '21:25', '21:45', '22:05']

export const demoSnapshots: DashboardData[] = [
  createSnapshot('2026-05-11 21:25:00', 738.82, 850.95, 565.46, [704, 711, 718, 721, 726, 744], [724, 681, 642, 604, 593, 569], [704, 706, 708, 711, 713, 712], [4000, 2000, 2000, 2000]),
  createSnapshot('2026-05-11 21:27:00', 730, 1050, 700, [709, 716, 721, 724, 732, 741], [728, 690, 655, 619, 601, 576], [707, 708, 710, 713, 715, 713], [4012, 1996, 2003, 1998]),
  createSnapshot('2026-05-11 21:29:00', 744.38, 936.2, 612.5, [713, 719, 724, 729, 739, 752], [716, 674, 641, 612, 588, 571], [710, 711, 712, 714, 716, 715], [3992, 2004, 1999, 2006]),
  createSnapshot('2026-05-11 21:31:00', 735.64, 912.74, 583.16, [706, 712, 720, 725, 733, 747], [721, 683, 651, 625, 604, 581], [706, 707, 709, 712, 714, 713], [4006, 2001, 2008, 1994])
]

export function getDemoSnapshot(): DashboardData {
  const index = Math.floor(Date.now() / 2400) % demoSnapshots.length
  return demoSnapshots[index]
}

function createSnapshot(
  timestamp: string,
  melt: number,
  gas: number,
  exhaust: number,
  curveA: number[],
  curveB: number[],
  curveC: number[],
  currents: number[]
): DashboardData {
  return {
    timestamp,
    systemStatus: '自动运行',
    temperatures: [
      { name: '熔炼温度', value: melt, unit: '℃', level: 'warning' },
      { name: '炉气温度', value: gas, unit: '℃', level: 'normal' },
      { name: '排气温度', value: exhaust, unit: '℃', level: 'cool' },
      { name: '保温温度', value: melt - 8.8, unit: '℃', level: 'warning' },
      { name: '炉膛温度', value: gas + 18.3, unit: '℃', level: 'normal' },
      { name: '排烟温度', value: exhaust + 5.2, unit: '℃', level: 'cool' }
    ],
    motorCurrents: [
      { name: '保持马达电流', value: currents[0], unit: 'A' },
      { name: '熔化1号马达电流', value: currents[1], unit: 'A' },
      { name: '熔化2号马达电流', value: currents[2], unit: 'A' },
      { name: '通道马达电流', value: currents[3], unit: 'A' }
    ],
    controlActuals: [
      { name: '保持马达电流', value: currents[0] },
      { name: '熔化1号马达电流', value: currents[1] },
      { name: '熔化2号马达电流', value: currents[2] },
      { name: '通道马达电流', value: currents[3] }
    ],
    controlSuggestions: [
      { name: '保持马达电流', value: 4000 },
      { name: '熔化1号马达电流', value: 2000 },
      { name: '熔化2号马达电流', value: 2000 },
      { name: '通道马达电流', value: 2000 }
    ],
    charts: [
      { title: '铝液温度', max: Math.max(...curveA), min: Math.min(...curveA), labels, values: curveA },
      { title: '炉气温度', max: Math.max(...curveB), min: Math.min(...curveB), labels, values: curveB },
      { title: '排气温度', max: Math.max(...curveC), min: Math.min(...curveC), labels, values: curveC }
    ]
  }
}
