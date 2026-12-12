export function formatDate(value: string | null | undefined): string {
  if (!value) return 'Unknown'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return new Intl.DateTimeFormat(undefined, {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
  }).format(date)
}

export function formatDateTime(value: string | null | undefined): string {
  if (!value) return 'Unknown'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return new Intl.DateTimeFormat(undefined, {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  }).format(date)
}

export function deadlineLabel(value: string | null | undefined): string {
  if (!value) return 'Deadline unknown'
  const deadline = new Date(`${value.slice(0, 10)}T23:59:59`)
  const now = new Date()
  const days = Math.ceil((deadline.getTime() - now.getTime()) / 86_400_000)
  if (days < 0) return 'Deadline passed'
  if (days === 0) return 'Deadline today'
  if (days === 1) return '1 day left'
  return `${days} days left`
}

export function titleCase(value: string | null | undefined): string {
  if (!value) return 'Unknown'
  return value
    .replaceAll('_', ' ')
    .replace(/\b\w/g, (letter) => letter.toUpperCase())
}

export function errorText(error: unknown): string {
  return error instanceof Error ? error.message : 'Something went wrong.'
}
