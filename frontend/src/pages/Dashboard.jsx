import { useEffect, useState } from "react";
import api from "../services/api";
import { StatusBadge, ConfidenceBadge } from "../components/common/StatusBadge";

export default function Dashboard() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  const fetchOverview = async () => {
    try {
      const res = await api.get("/api/dashboard/overview");
      setData(res.data);
      setError("");
    } catch (err) {
      setError("Unable to load dashboard data from backend.");
    }
  };

  useEffect(() => {
    fetchOverview();
    const id = setInterval(fetchOverview, 5000);
    return () => clearInterval(id);
  }, []);

  if (error) return <div className="p-4 bg-rose-50 text-rose-700 rounded-lg">{error}</div>;
  if (!data) return <div className="text-slate-500">Loading institutional overview...</div>;

  const kpis = [
    { label: "Total Cameras", value: data.total_cameras },
    { label: "Online Cameras", value: data.online_cameras },
    { label: "Offline Cameras", value: data.offline_cameras },
    { label: "Classrooms", value: data.total_classrooms },
    { label: "Teachers", value: data.total_teachers },
    { label: "Teachers Detected Now", value: data.teachers_currently_detected },
    { label: "Late Starts / Not Attended", value: data.alerts_summary.late_starts + data.alerts_summary.not_attended },
    { label: "Early Ends", value: data.alerts_summary.early_ends },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-slate-900">Institutional Dashboard</h2>
        <p className="text-sm text-slate-500">Real-time classroom presence & punctuality overview</p>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {kpis.map((item) => (
          <div key={item.label} className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
            <p className="text-xs font-medium text-slate-500 uppercase">{item.label}</p>
            <p className="text-2xl font-bold text-slate-900 mt-1">{item.value}</p>
          </div>
        ))}
      </div>

      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="p-4 border-b border-slate-200 flex justify-between items-center">
          <h3 className="font-semibold text-slate-800">Live Scheduled Class Status</h3>
          <span className="text-xs text-slate-500">Auto-refreshes every 5s</span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 text-slate-600 border-b border-slate-200">
              <tr>
                <th className="py-3 px-4">Room / Period</th>
                <th className="py-3 px-4">Teacher</th>
                <th className="py-3 px-4">Teacher Present</th>
                <th className="py-3 px-4">Confidence</th>
                <th className="py-3 px-4">Start Status</th>
                <th className="py-3 px-4">End Status</th>
                <th className="py-3 px-4">Presence (75% Rule)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.live_sessions.length === 0 ? (
                <tr>
                  <td colSpan={7} className="py-6 text-center text-slate-500">
                    No active attendance sessions recorded yet. Run AI inference or demo mode to see live updates.
                  </td>
                </tr>
              ) : (
                data.live_sessions.map((s) => (
                  <tr key={s.id} className="hover:bg-slate-50">
                    <td className="py-3 px-4 font-medium">{s.classroom_name} ({s.period_name})</td>
                    <td className="py-3 px-4">{s.teacher_name}</td>
                    <td className="py-3 px-4"><StatusBadge status={s.teacher_present} /></td>
                    <td className="py-3 px-4"><ConfidenceBadge score={s.confidence_score} color={s.confidence_color} /></td>
                    <td className="py-3 px-4"><StatusBadge status={s.start_status} /></td>
                    <td className="py-3 px-4"><StatusBadge status={s.end_status} /></td>
                    <td className="py-3 px-4">
                      {s.presence_ratio}% (<StatusBadge status={s.meets_75_percent} />)
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
