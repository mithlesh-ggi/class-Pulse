import { useEffect, useState } from "react";
import api from "../services/api";
import { StatusBadge } from "../components/common/StatusBadge";

export default function Reports() {
  const [startReports, setStartReports] = useState([]);
  const [earlyEndReports, setEarlyEndReports] = useState([]);
  const [summaries, setSummaries] = useState([]);

  useEffect(() => {
    api.get("/api/reports/class-start").then((r) => setStartReports(r.data));
    api.get("/api/reports/early-end").then((r) => setEarlyEndReports(r.data));
    api.get("/api/reports/summary").then((r) => setSummaries(r.data));
  }, []);

  const downloadExport = async (type) => {
    const res = await api.get(`/api/reports/export/${type}`, { responseType: "blob" });
    const url = window.URL.createObjectURL(new Blob([res.data]));
    const a = document.createElement("a");
    a.href = url;
    a.download = `classpulse_report.${type}`;
    a.click();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap justify-between items-center gap-4">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">Punctuality & Session Reports</h2>
          <p className="text-sm text-slate-500">Real-time Class Start Reports, Early End Reports & 75% Summaries</p>
        </div>
        <div className="flex gap-2">
          <button onClick={() => downloadExport("csv")} className="px-4 py-2 bg-white border border-slate-300 rounded-lg text-sm font-medium hover:bg-slate-50">
            Export CSV
          </button>
          <button onClick={() => downloadExport("pdf")} className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-medium hover:bg-blue-700">
            Export PDF
          </button>
        </div>
      </div>

      {/* Report 1: Class Start Report */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="p-4 border-b border-slate-200 bg-amber-50/50">
          <h3 className="font-semibold text-slate-800">Report 1: Class Start Report (Late Start & Not Attended)</h3>
        </div>
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-50 text-slate-600 border-b">
            <tr>
              <th className="py-2.5 px-4">Date / Room / Period</th>
              <th className="py-2.5 px-4">Teacher</th>
              <th className="py-2.5 px-4">Scheduled Start</th>
              <th className="py-2.5 px-4">Actual Start</th>
              <th className="py-2.5 px-4">Minutes Late</th>
              <th className="py-2.5 px-4">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y">
            {startReports.length === 0 ? (
              <tr><td colSpan={6} className="p-4 text-center text-slate-500">No Late Start or Not Attended incidents recorded.</td></tr>
            ) : startReports.map((r) => (
              <tr key={r.id}>
                <td className="py-2.5 px-4">{r.session_date} | {r.classroom_name} | {r.period_name}</td>
                <td className="py-2.5 px-4">{r.teacher_name}</td>
                <td className="py-2.5 px-4">{r.scheduled_start}</td>
                <td className="py-2.5 px-4">{r.actual_start_time || "Not attended"}</td>
                <td className="py-2.5 px-4">{r.minutes_late} min</td>
                <td className="py-2.5 px-4"><StatusBadge status={r.start_status} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Report 2: Early End Report */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="p-4 border-b border-slate-200 bg-orange-50/50">
          <h3 className="font-semibold text-slate-800">Report 2: Early End Report</h3>
        </div>
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-50 text-slate-600 border-b">
            <tr>
              <th className="py-2.5 px-4">Date / Room / Period</th>
              <th className="py-2.5 px-4">Teacher</th>
              <th className="py-2.5 px-4">Scheduled End</th>
              <th className="py-2.5 px-4">Actual End</th>
              <th className="py-2.5 px-4">Minutes Ended Early</th>
              <th className="py-2.5 px-4">Return Time</th>
              <th className="py-2.5 px-4">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y">
            {earlyEndReports.length === 0 ? (
              <tr><td colSpan={7} className="p-4 text-center text-slate-500">No Early End incidents recorded.</td></tr>
            ) : earlyEndReports.map((r) => (
              <tr key={r.id}>
                <td className="py-2.5 px-4">{r.session_date} | {r.classroom_name} | {r.period_name}</td>
                <td className="py-2.5 px-4">{r.teacher_name}</td>
                <td className="py-2.5 px-4">{r.scheduled_end}</td>
                <td className="py-2.5 px-4">{r.actual_end_time}</td>
                <td className="py-2.5 px-4">{r.minutes_ended_early} min</td>
                <td className="py-2.5 px-4">{r.return_time || "Did not return"}</td>
                <td className="py-2.5 px-4"><StatusBadge status={r.end_status} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* End-of-Class Summary */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="p-4 border-b border-slate-200">
          <h3 className="font-semibold text-slate-800">End-of-Class Presence Summary (75% Criterion)</h3>
        </div>
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-50 text-slate-600 border-b">
            <tr>
              <th className="py-2.5 px-4">Date / Room</th>
              <th className="py-2.5 px-4">Teacher</th>
              <th className="py-2.5 px-4">Detected Time</th>
              <th className="py-2.5 px-4">Presence Ratio</th>
              <th className="py-2.5 px-4">Meets 75% Criterion</th>
            </tr>
          </thead>
          <tbody className="divide-y">
            {summaries.map((r) => (
              <tr key={r.id}>
                <td className="py-2.5 px-4">{r.session_date} | {r.classroom_name} ({r.period_name})</td>
                <td className="py-2.5 px-4">{r.teacher_name}</td>
                <td className="py-2.5 px-4">{r.detected_minutes} / {r.scheduled_minutes} min</td>
                <td className="py-2.5 px-4">{r.presence_ratio}%</td>
                <td className="py-2.5 px-4"><StatusBadge status={r.meets_75_percent} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
