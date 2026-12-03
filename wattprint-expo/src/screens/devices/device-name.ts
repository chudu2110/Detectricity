export function deviceDisplayName(name: string, type?: string) {
  if (type === 'other') return 'Other';
  return name.replace(/([^\s\d])(\d+)$/, '$1 $2');
}

export function deviceGroupName(name: string, type?: string) {
  if (type === 'other') return 'Other';
  return deviceDisplayName(name, type).replace(/\s+\d+$/, '');
}
