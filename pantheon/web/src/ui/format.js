const MONTH_STARTS = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334, 365];
const DIRECTIONS = ['北', '東北', '東', '東南', '南', '西南', '西', '西北'];

export const DAY_PRESETS = [
  { day: 80, name: '春分' },
  { day: 111, name: '羅馬建城日' },
  { day: 172, name: '夏至' },
  { day: 266, name: '秋分' },
  { day: 355, name: '冬至' },
];

export const WEATHERS = [
  { id: 'clear', name: '晴' },
  { id: 'fair', name: '多雲' },
  { id: 'overcast', name: '陰' },
  { id: 'rain', name: '雨' },
  { id: 'storm', name: '雷雨' },
  { id: 'fog', name: '霧' },
  { id: 'snow', name: '雪' },
];

export const PLACES = {
  piazza: { title: '圓形廣場', latin: 'PIAZZA DELLA ROTONDA' },
  portico: { title: '門廊', latin: 'PRONAOS' },
  passage: { title: '通道', latin: 'FAVCES' },
  rotunda: { title: '圓廳', latin: 'ROTVNDA' },
  exedra: { title: '龕室', latin: 'EXEDRA' },
  roof: { title: '屋頂', latin: 'TECTVM' },
  air: { title: '上空', latin: 'AER' },
};

export function clock(hour) {
  const minutes = Math.floor((((hour % 24) + 24) % 24) * 60 + 0.5) % 1440;
  return `${String(Math.floor(minutes / 60)).padStart(2, '0')}:${String(minutes % 60).padStart(2, '0')}`;
}

export function monthOf(day) {
  const index = Math.min(365, Math.max(1, Math.round(day)));
  const month = MONTH_STARTS.findIndex((start, k) => index > start && index <= MONTH_STARTS[k + 1]);
  return { month: month + 1, date: index - MONTH_STARTS[month] };
}

export function dateLabel(day) {
  const { month, date } = monthOf(day);
  return `${month} 月 ${date} 日`;
}

export function dayName(day) {
  return DAY_PRESETS.find((preset) => preset.day === Math.round(day))?.name ?? '';
}

export function directionName(heading) {
  return DIRECTIONS[Math.round((((heading % 360) + 360) % 360) / 45) % 8];
}

export function signed(value, digits = 1) {
  const text = Math.abs(value).toFixed(digits);
  return value < -0.0001 ? `−${text}` : value > 0.0001 ? `+${text}` : text;
}
