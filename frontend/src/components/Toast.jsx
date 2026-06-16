import { useEffect } from 'react';
import { FiCheck, FiAlertCircle, FiInfo, FiX } from 'react-icons/fi';

const STYLES = {
  success: { icon: FiCheck, bg: 'bg-emerald-500/15 border-emerald-500/25 text-emerald-300' },
  error:   { icon: FiAlertCircle, bg: 'bg-red-500/15 border-red-500/25 text-red-300' },
  info:    { icon: FiInfo, bg: 'bg-blue-500/15 border-blue-500/25 text-blue-300' },
};

function Toast({ id, type, message, onDismiss }) {
  const { icon: Icon, bg } = STYLES[type] || STYLES.info;
  useEffect(() => { const t = setTimeout(() => onDismiss(id), 5000); return () => clearTimeout(t); }, [id, onDismiss]);
  return (
    <div className={`flex items-center gap-3 px-4 py-3 rounded-2xl border shadow-lg ${bg} animate-fadeUp`}>
      <Icon size={16} />
      <span className="text-sm flex-1">{message}</span>
      <button onClick={() => onDismiss(id)} className="opacity-50 hover:opacity-100"><FiX size={14} /></button>
    </div>
  );
}

export default function ToastContainer({ toasts, onDismiss }) {
  if (toasts.length === 0) return null;
  return (
    <div className="fixed top-5 right-5 z-50 flex flex-col gap-2 w-80">
      {toasts.map(t => <Toast key={t.id} {...t} onDismiss={onDismiss} />)}
    </div>
  );
}
