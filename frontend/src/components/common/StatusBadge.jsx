export function StatusBadge({ status }) {
  const styles = {
    "Started on time": "bg-emerald-50 text-emerald-700 border-emerald-200",
    "Ended on time": "bg-emerald-50 text-emerald-700 border-emerald-200",
    "In progress": "bg-blue-50 text-blue-700 border-blue-200",
    "Late start": "bg-amber-50 text-amber-700 border-amber-200",
    "Ended early": "bg-orange-50 text-orange-700 border-orange-200",
    "Not attended": "bg-rose-50 text-rose-700 border-rose-200",
    "No data": "bg-slate-100 text-slate-600 border-slate-300",
    "online": "bg-emerald-50 text-emerald-700 border-emerald-200",
    "offline": "bg-rose-50 text-rose-700 border-rose-200",
    "YES": "bg-emerald-50 text-emerald-700 border-emerald-200",
    "NO": "bg-rose-50 text-rose-700 border-rose-200",
  };
  const cls = styles[status] || "bg-slate-100 text-slate-700 border-slate-200";
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${cls}`}>
      {status}
    </span>
  );
}

export function ConfidenceBadge({ score, color }) {
  const styles = {
    Green: "bg-emerald-100 text-emerald-800 border-emerald-300",
    Yellow: "bg-amber-100 text-amber-800 border-amber-300",
    Red: "bg-rose-100 text-rose-800 border-rose-300",
    Gray: "bg-slate-100 text-slate-500 border-slate-200",
  };
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded text-xs font-semibold border ${styles[color] || styles.Gray}`}>
      {score || "N/A"}
    </span>
  );
}
