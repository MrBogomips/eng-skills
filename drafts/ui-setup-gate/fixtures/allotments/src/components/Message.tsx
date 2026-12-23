interface Props { kind: 'info' | 'error'; text: string }

export function Message({ kind, text }: Props) {
  return <div style={{ color: kind === 'error' ? '#a63d2f' : '#555', padding: 8 }}>{text}</div>
}
