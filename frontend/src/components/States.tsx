interface StateProps {
  title: string
  message?: string
  actionLabel?: string
  onAction?: () => void
}

export function LoadingState({ title, message }: Omit<StateProps, 'actionLabel' | 'onAction'>) {
  return (
    <div
      role="status"
      className="rounded-2xl border border-[#EAE8E1] bg-white px-6 py-12 text-center shadow-sm"
    >
      <div className="mx-auto h-9 w-9 animate-spin rounded-full border-4 border-indigo-100 border-t-indigo-600" />
      <h2 className="mt-4 text-base font-semibold text-[#141414]">{title}</h2>
      {message ? <p className="mt-1 text-sm text-[#7A7A7A]">{message}</p> : null}
    </div>
  )
}

export function ErrorState({ title, message, actionLabel, onAction }: StateProps) {
  return (
    <div
      role="alert"
      className="rounded-2xl border border-rose-200 bg-rose-50 px-6 py-8 text-center"
    >
      <h2 className="text-base font-semibold text-rose-900">{title}</h2>
      {message ? (
        <p className="mx-auto mt-2 max-w-2xl text-sm leading-6 text-rose-700">{message}</p>
      ) : null}
      {actionLabel && onAction ? (
        <button
          type="button"
          onClick={onAction}
          className="mt-4 rounded-lg bg-rose-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-rose-700"
        >
          {actionLabel}
        </button>
      ) : null}
    </div>
  )
}

export function EmptyState({ title, message, actionLabel, onAction }: StateProps) {
  return (
    <div className="rounded-2xl border border-dashed border-slate-300 bg-white px-6 py-12 text-center">
      <h2 className="text-base font-semibold text-[#141414]">{title}</h2>
      {message ? (
        <p className="mx-auto mt-2 max-w-xl text-sm leading-6 text-[#7A7A7A]">{message}</p>
      ) : null}
      {actionLabel && onAction ? (
        <button
          type="button"
          onClick={onAction}
          className="mt-4 rounded-lg bg-[#141414] px-4 py-2 text-sm font-semibold text-white transition hover:bg-[#2A2A2A]"
        >
          {actionLabel}
        </button>
      ) : null}
    </div>
  )
}

export function PageHeader({
  eyebrow,
  title,
  description,
}: {
  eyebrow: string
  title: string
  description: string
}) {
  return (
    <header className="mb-6">
      <p className="text-xs font-bold uppercase tracking-[0.18em] text-[#141414]">
        {eyebrow}
      </p>
      <h1 className="mt-2 text-3xl font-bold tracking-tight text-[#141414]">{title}</h1>
      <p className="mt-2 max-w-3xl text-sm leading-6 text-[#7A7A7A]">{description}</p>
    </header>
  )
}
