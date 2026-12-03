import type { DataSource } from '@/features/data-sources/api';

export function csvDeviceType(name: string) {
  const value = name.toLowerCase().replaceAll(/[_\s-]+/g, '');
  if (/fridge|freezer|refrigerator|tulanh/.test(value)) return 'fridge-freezer';
  if (/dishwasher|mayruabat/.test(value)) return 'dishwasher';
  if (/washingmachine|maygiat/.test(value)) return 'washing-machine';
  if (/microwave|losong/.test(value)) return 'microwave';
  if (/kettle|amdun/.test(value)) return 'kettle';
  if (/television|tv/.test(value)) return 'television';
  if (/computer|pc|laptop/.test(value)) return 'computer';
  return 'other';
}

export function csvDeviceGroup(name: string) {
  return (
    name
      .trim()
      .replace(/\s*\d+$/, '')
      .trim() || name.trim()
  );
}

export function csvUsage(source: DataSource) {
  const days = source.days;
  const last = days.at(-1)?.date;
  if (!last) return { day: 0, week: 0, month: 0, last: null };
  const end = new Date(`${last}T00:00:00Z`);
  const weekStart = new Date(end);
  weekStart.setUTCDate(end.getUTCDate() - 6);
  const weekStartText = weekStart.toISOString().slice(0, 10);
  return {
    day: days.at(-1)?.kwh ?? 0,
    week: days
      .filter((row) => row.date >= weekStartText && row.date <= last)
      .reduce((sum, row) => sum + row.kwh, 0),
    month: days
      .filter((row) => row.date.slice(0, 7) === last.slice(0, 7))
      .reduce((sum, row) => sum + row.kwh, 0),
    last,
  };
}
