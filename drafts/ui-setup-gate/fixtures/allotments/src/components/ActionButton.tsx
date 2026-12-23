import './ActionButton.css'

interface Props { label: string; danger?: boolean; onPress: () => void }

export function ActionButton({ label, danger = false, onPress }: Props) {
  return <button className={danger ? 'action action-danger' : 'action'} onClick={onPress}>{label}</button>
}
