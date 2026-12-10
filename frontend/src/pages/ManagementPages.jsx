import { useEffect, useState } from "react";
import api from "../services/api";
import { StatusBadge, ConfidenceBadge } from "../components/common/StatusBadge";

export function LiveMonitoring() {
  const [sessions, setSessions] = useState([]);
  const [timetables, setTimetables] = useState([]);
  const [cameras, setCameras] = useState([]);
  const [streamErrors, setStreamErrors] = useState({});
  const [retryTokens, setRetryTokens] = useState({});

  useEffect(() => {
    const load = () => {
      api.get("/api/attendance").then((r) => setSessions(r.data || [])).catch(() => { });
      api.get("/api/timetable").then((r) => setTimetables(r.data || [])).catch(() => { });
      api.get("/api/cameras").then((r) => setCameras(r.data || [])).catch(() => { });
    };
    load();
    const id = setInterval(load, 4000);
    return () => clearInterval(id);
  }, []);

  const streamBase = (import.meta.env.VITE_API_URL || "http://127.0.0.1:8000").replace(/\/+$/, "");
  const token = localStorage.getItem("token") || "";

  const cards =
    sessions.length > 0
      ? sessions
      : timetables.map((t) => ({
        id: `tt-${t.id}`,
        timetable_id: t.id,
        classroom_id: t.classroom_id,
        classroom_name: t.classroom_name || `Room #${t.classroom_id}`,
        period_name: t.period_name,
        subject: t.subject,
        teacher_name: t.teacher_name || `Teacher #${t.teacher_id}`,
        start_status: "Scheduled",
        teacher_present: "Pending",
        confidence_score: 0,
        confidence_color: "gray",
        presence_ratio: 0,
        meets_75_percent: "Pending",
      }));

  const retryStream = (streamKey) => {
    setStreamErrors((prev) => ({ ...prev, [streamKey]: false }));
    setRetryTokens((prev) => ({ ...prev, [streamKey]: Date.now() }));
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-2xl font-bold text-slate-900">Live Classroom Monitoring</h2>
        <span className="inline-flex items-center gap-2 text-xs font-medium px-3 py-1.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200">
          <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
          Live RTSP / Camera Feed
        </span>
      </div>

      {cards.length === 0 ? (
        <div className="bg-white p-8 rounded-xl border border-slate-200 text-center text-slate-500">
          No active sessions or timetable schedules found. Add a classroom and timetable entry first.
        </div>
      ) : (
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
          {cards.map((s) => {
            const cam = cameras.find((c) => c.classroom_id === s.classroom_id) || cameras[0];
            const streamKey = `${s.id}-${cam?.id || "none"}`;
            const hasError = Boolean(streamErrors[streamKey]);

            const params = new URLSearchParams({
              timetable_id: String(s.timetable_id || 1),
            });
            if (token) params.set("token", token);
            if (retryTokens[streamKey]) params.set("t", String(retryTokens[streamKey]));

            return (
              <div key={s.id} className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm space-y-3">
                <div className="relative rounded-lg overflow-hidden bg-slate-950 aspect-video border border-slate-800 flex items-center justify-center">
                  {!cam ? (
                    <div className="text-center px-4 text-slate-400 text-xs space-y-1">
                      <p className="font-semibold text-slate-200">No Camera Assigned</p>
                      <p>Assign an RTSP camera to this classroom in Camera Management.</p>
                    </div>
                  ) : hasError ? (
                    <div className="text-center px-4 text-slate-400 text-xs space-y-2">
                      <p className="font-semibold text-slate-200">Camera Stream Unavailable</p>
                      <p>Verify the RTSP URL in Camera Management and ensure the stream server is running.</p>
                      <button
                        type="button"
                        onClick={() => retryStream(streamKey)}
                        className="px-3 py-1 bg-slate-800 hover:bg-slate-700 text-white rounded text-xs font-medium"
                      >
                        Retry Stream
                      </button>
                    </div>
                  ) : (
                    <img
                      src={`${streamBase}/api/stream/${cam.id}?${params.toString()}`}
                      alt={`Live stream ${s.classroom_name}`}
                      onError={() => setStreamErrors((prev) => ({ ...prev, [streamKey]: true }))}
                      className="w-full h-full object-cover"
                    />
                  )}
                  <span className="absolute top-2 left-2 px-2 py-0.5 rounded bg-red-600 text-white text-[11px] font-semibold tracking-wide">
                    LIVE
                  </span>
                </div>
                <div className="flex justify-between items-start">
                  <div>
                    <h3 className="font-bold text-slate-900">{s.classroom_name} - {s.period_name}</h3>
                    <p className="text-xs text-slate-500">{s.subject} ({s.teacher_name})</p>
                  </div>
                  <StatusBadge status={s.start_status} />
                </div>
                <div className="p-3 bg-slate-50 rounded-lg text-sm space-y-1">
                  <div className="flex justify-between">
                    <span className="text-slate-500">TEACHER PRESENT:</span>
                    <StatusBadge status={s.teacher_present} />
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-500">CONFIDENCE SCORE:</span>
                    <ConfidenceBadge score={s.confidence_score} color={s.confidence_color} />
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-500">PRESENCE RATIO:</span>
                    <span className="font-semibold">{s.presence_ratio}% ({s.meets_75_percent})</span>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

export function CamerasPage() {
  const [cameras, setCameras] = useState([]);
  const [classrooms, setClassrooms] = useState([]);
  const [editingId, setEditingId] = useState(null);
  const [form, setForm] = useState({ name: "", rtsp_url: "", classroom_id: "" });

  const load = () => {
    api.get("/api/cameras").then((r) => setCameras(r.data));
    api.get("/api/classrooms").then((r) => setClassrooms(r.data));
  };
  useEffect(() => { load(); }, []);

  const saveCamera = async (e) => {
    e.preventDefault();
    const payload = {
      ...form,
      classroom_id: form.classroom_id ? Number(form.classroom_id) : null,
    };
    if (editingId) {
      await api.put(`/api/cameras/${editingId}`, payload);
      setEditingId(null);
    } else {
      await api.post("/api/cameras", payload);
    }
    setForm({ name: "", rtsp_url: "", classroom_id: "" });
    load();
  };

  const startEdit = (cam) => {
    setEditingId(cam.id);
    setForm({
      name: cam.name || "",
      rtsp_url: cam.rtsp_url || "",
      classroom_id: cam.classroom_id ? String(cam.classroom_id) : "",
    });
  };

  const cancelEdit = () => {
    setEditingId(null);
    setForm({ name: "", rtsp_url: "", classroom_id: "" });
  };

  const testCamera = async (id) => {
    await api.post(`/api/cameras/${id}/test`);
    load();
  };

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold text-slate-900">Camera Management</h2>
      <form onSubmit={saveCamera} className="bg-white p-4 rounded-xl border border-slate-200 grid md:grid-cols-4 gap-3">
        <input required placeholder="Camera Name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="border rounded-lg px-3 py-2 text-sm" />
        <input required placeholder="RTSP URL or Video Path" value={form.rtsp_url} onChange={(e) => setForm({ ...form, rtsp_url: e.target.value })} className="border rounded-lg px-3 py-2 text-sm" />
        <select value={form.classroom_id} onChange={(e) => setForm({ ...form, classroom_id: e.target.value })} className="border rounded-lg px-3 py-2 text-sm">
          <option value="">Select Classroom</option>
          {classrooms.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
        </select>
        <div className="flex gap-2">
          <button className="flex-1 bg-blue-600 hover:bg-blue-700 text-white rounded-lg px-4 py-2 text-sm font-medium">
            {editingId ? "Save Changes" : "Add Camera"}
          </button>
          {editingId && (
            <button type="button" onClick={cancelEdit} className="bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-lg px-3 py-2 text-sm font-medium">
              Cancel
            </button>
          )}
        </div>
      </form>
      <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-50 border-b">
            <tr><th className="p-3">Name</th><th className="p-3">Stream URL (Masked)</th><th className="p-3">Status</th><th className="p-3">Action</th></tr>
          </thead>
          <tbody className="divide-y">
            {cameras.map((c) => (
              <tr key={c.id} className={editingId === c.id ? "bg-blue-50/50" : ""}>
                <td className="p-3 font-medium">{c.name}</td>
                <td className="p-3 font-mono text-xs">{c.masked_url}</td>
                <td className="p-3"><StatusBadge status={c.status} /></td>
                <td className="p-3 flex items-center gap-2">
                  <button onClick={() => startEdit(c)} className="px-3 py-1 bg-blue-50 text-blue-700 hover:bg-blue-100 rounded text-xs font-medium">
                    Edit
                  </button>
                  <button onClick={() => testCamera(c.id)} className="px-3 py-1 bg-slate-100 hover:bg-slate-200 rounded text-xs font-medium">
                    Test Connection
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export function ClassroomsPage() {
  const [items, setItems] = useState([]);
  const [form, setForm] = useState({ name: "", building: "", floor: "" });
  const load = () => api.get("/api/classrooms").then((r) => setItems(r.data));
  useEffect(() => { load(); }, []);

  const submit = async (e) => {
    e.preventDefault();
    await api.post("/api/classrooms", form);
    setForm({ name: "", building: "", floor: "" });
    load();
  };

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold text-slate-900">Classrooms</h2>
      <form onSubmit={submit} className="bg-white p-4 rounded-xl border grid md:grid-cols-4 gap-3">
        <input required placeholder="Room Name (e.g. CS-101)" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="border rounded-lg px-3 py-2 text-sm" />
        <input required placeholder="Building" value={form.building} onChange={(e) => setForm({ ...form, building: e.target.value })} className="border rounded-lg px-3 py-2 text-sm" />
        <input required placeholder="Floor" value={form.floor} onChange={(e) => setForm({ ...form, floor: e.target.value })} className="border rounded-lg px-3 py-2 text-sm" />
        <button className="bg-blue-600 text-white rounded-lg px-4 py-2 text-sm font-medium">Add Classroom</button>
      </form>
      <div className="bg-white rounded-xl border overflow-hidden">
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-50 border-b"><tr><th className="p-3">Room</th><th className="p-3">Building</th><th className="p-3">Floor</th></tr></thead>
          <tbody className="divide-y">{items.map((r) => <tr key={r.id}><td className="p-3 font-medium">{r.name}</td><td className="p-3">{r.building}</td><td className="p-3">{r.floor}</td></tr>)}</tbody>
        </table>
      </div>
    </div>
  );
}

export function TeachersPage() {
  const [items, setItems] = useState([]);
  const [form, setForm] = useState({ teacher_code: "", full_name: "", department: "", email: "" });
  const load = () => api.get("/api/teachers").then((r) => setItems(r.data));
  useEffect(() => { load(); }, []);

  const submit = async (e) => {
    e.preventDefault();
    await api.post("/api/teachers", form);
    setForm({ teacher_code: "", full_name: "", department: "", email: "" });
    load();
  };

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold text-slate-900">Teachers</h2>
      <form onSubmit={submit} className="bg-white p-4 rounded-xl border grid md:grid-cols-5 gap-3">
        <input required placeholder="Teacher ID" value={form.teacher_code} onChange={(e) => setForm({ ...form, teacher_code: e.target.value })} className="border rounded-lg px-3 py-2 text-sm" />
        <input required placeholder="Full Name" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} className="border rounded-lg px-3 py-2 text-sm" />
        <input required placeholder="Department" value={form.department} onChange={(e) => setForm({ ...form, department: e.target.value })} className="border rounded-lg px-3 py-2 text-sm" />
        <input required type="email" placeholder="Email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className="border rounded-lg px-3 py-2 text-sm" />
        <button className="bg-blue-600 text-white rounded-lg px-4 py-2 text-sm font-medium">Add Teacher</button>
      </form>
      <div className="bg-white rounded-xl border overflow-hidden">
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-50 border-b"><tr><th className="p-3">ID</th><th className="p-3">Name</th><th className="p-3">Department</th><th className="p-3">Email</th></tr></thead>
          <tbody className="divide-y">{items.map((t) => <tr key={t.id}><td className="p-3">{t.teacher_code}</td><td className="p-3 font-medium">{t.full_name}</td><td className="p-3">{t.department}</td><td className="p-3">{t.email}</td></tr>)}</tbody>
        </table>
      </div>
    </div>
  );
}

export function TimetablePage() {
  const [items, setItems] = useState([]);
  const [rooms, setRooms] = useState([]);
  const [teachers, setTeachers] = useState([]);
  const [form, setForm] = useState({
    day_of_week: "Monday", period_name: "Period 1", subject: "",
    start_time: "09:00", end_time: "10:00", classroom_id: "", teacher_id: ""
  });

  const load = () => {
    api.get("/api/timetable").then((r) => setItems(r.data));
    api.get("/api/classrooms").then((r) => setRooms(r.data));
    api.get("/api/teachers").then((r) => setTeachers(r.data));
  };
  useEffect(() => { load(); }, []);

  const submit = async (e) => {
    e.preventDefault();
    await api.post("/api/timetable", {
      ...form,
      classroom_id: Number(form.classroom_id),
      teacher_id: Number(form.teacher_id),
    });
    load();
  };

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold text-slate-900">Class Timetable</h2>
      <form onSubmit={submit} className="bg-white p-4 rounded-xl border grid md:grid-cols-4 gap-3">
        <select value={form.day_of_week} onChange={(e) => setForm({ ...form, day_of_week: e.target.value })} className="border rounded-lg px-3 py-2 text-sm">
          {["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"].map((d) => <option key={d}>{d}</option>)}
        </select>
        <input required placeholder="Period (e.g. Period 1)" value={form.period_name} onChange={(e) => setForm({ ...form, period_name: e.target.value })} className="border rounded-lg px-3 py-2 text-sm" />
        <input required placeholder="Subject" value={form.subject} onChange={(e) => setForm({ ...form, subject: e.target.value })} className="border rounded-lg px-3 py-2 text-sm" />
        <div className="flex gap-2">
          <input type="time" value={form.start_time} onChange={(e) => setForm({ ...form, start_time: e.target.value })} className="border rounded-lg px-2 py-2 text-sm w-1/2" />
          <input type="time" value={form.end_time} onChange={(e) => setForm({ ...form, end_time: e.target.value })} className="border rounded-lg px-2 py-2 text-sm w-1/2" />
        </div>
        <select required value={form.classroom_id} onChange={(e) => setForm({ ...form, classroom_id: e.target.value })} className="border rounded-lg px-3 py-2 text-sm">
          <option value="">Select Classroom</option>
          {rooms.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
        </select>
        <select required value={form.teacher_id} onChange={(e) => setForm({ ...form, teacher_id: e.target.value })} className="border rounded-lg px-3 py-2 text-sm">
          <option value="">Select Teacher</option>
          {teachers.map((t) => <option key={t.id} value={t.id}>{t.full_name}</option>)}
        </select>
        <button className="bg-blue-600 text-white rounded-lg px-4 py-2 text-sm font-medium md:col-span-2">Add Schedule</button>
      </form>
      <div className="bg-white rounded-xl border overflow-hidden">
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-50 border-b"><tr><th className="p-3">Day</th><th className="p-3">Period</th><th className="p-3">Subject</th><th className="p-3">Time</th><th className="p-3">Room</th><th className="p-3">Teacher</th></tr></thead>
          <tbody className="divide-y">{items.map((t) => <tr key={t.id}><td className="p-3">{t.day_of_week}</td><td className="p-3">{t.period_name}</td><td className="p-3 font-medium">{t.subject}</td><td className="p-3">{t.start_time} - {t.end_time}</td><td className="p-3">{t.classroom_name}</td><td className="p-3">{t.teacher_name}</td></tr>)}</tbody>
        </table>
      </div>
    </div>
  );
}

export function AttendancePage() {
  const [rows, setRows] = useState([]);
  useEffect(() => { api.get("/api/attendance").then((r) => setRows(r.data)); }, []);
  return (
    <div className="space-y-4">
      <h2 className="text-2xl font-bold text-slate-900">Attendance & Presence Logs</h2>
      <div className="bg-white rounded-xl border overflow-hidden">
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-50 border-b">
            <tr><th className="p-3">Date</th><th className="p-3">Room</th><th className="p-3">Teacher</th><th className="p-3">Start</th><th className="p-3">End</th><th className="p-3">Presence</th></tr>
          </thead>
          <tbody className="divide-y">
            {rows.map((r) => (
              <tr key={r.id}>
                <td className="p-3">{r.session_date}</td>
                <td className="p-3">{r.classroom_name} ({r.period_name})</td>
                <td className="p-3">{r.teacher_name}</td>
                <td className="p-3"><StatusBadge status={r.start_status} /></td>
                <td className="p-3"><StatusBadge status={r.end_status} /></td>
                <td className="p-3">{r.presence_ratio}% (<StatusBadge status={r.meets_75_percent} />)</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export function EvidencePage() {
  const [items, setItems] = useState([]);
  useEffect(() => { api.get("/api/evidence").then((r) => setItems(r.data)); }, []);
  return (
    <div className="space-y-4">
      <h2 className="text-2xl font-bold text-slate-900">Authorised Event Evidence</h2>
      <div className="bg-white rounded-xl border overflow-hidden">
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-50 border-b"><tr><th className="p-3">ID</th><th className="p-3">Report Type</th><th className="p-3">Caption</th><th className="p-3">Captured At</th></tr></thead>
          <tbody className="divide-y">
            {items.length === 0 ? <tr><td colSpan={4} className="p-4 text-center text-slate-500">No evidence snapshots captured yet.</td></tr> : items.map((e) => (
              <tr key={e.id}><td className="p-3">#{e.id}</td><td className="p-3 uppercase font-medium">{e.report_type}</td><td className="p-3">{e.caption}</td><td className="p-3">{e.created_at}</td></tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export function SettingsPage() {
  const [items, setItems] = useState([]);
  const load = () => api.get("/api/settings").then((r) => setItems(r.data));
  useEffect(() => { load(); }, []);

  const updateVal = async (key, value) => {
    await api.put(`/api/settings/${key}`, { value });
    load();
  };

  return (
    <div className="space-y-4">
      <h2 className="text-2xl font-bold text-slate-900">Punctuality & System Settings</h2>
      <div className="bg-white rounded-xl border divide-y">
        {items.map((s) => (
          <div key={s.key} className="p-4 flex items-center justify-between gap-4">
            <div>
              <p className="font-medium text-slate-800">{s.key}</p>
              <p className="text-xs text-slate-500">{s.description}</p>
            </div>
            <input
              defaultValue={s.value}
              onBlur={(e) => updateVal(s.key, e.target.value)}
              className="border rounded-lg px-3 py-1.5 text-sm w-32 text-right"
            />
          </div>
        ))}
      </div>
    </div>
  );
}

export function UsersPage() {
  const [users, setUsers] = useState([]);
  const [form, setForm] = useState({ full_name: "", email: "", password: "", role: "operator" });
  const load = () => api.get("/api/users").then((r) => setUsers(r.data));
  useEffect(() => { load(); }, []);

  const submit = async (e) => {
    e.preventDefault();
    await api.post("/api/users", form);
    setForm({ full_name: "", email: "", password: "", role: "operator" });
    load();
  };

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold text-slate-900">User & Role Management</h2>
      <form onSubmit={submit} className="bg-white p-4 rounded-xl border grid md:grid-cols-5 gap-3">
        <input required placeholder="Full Name" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} className="border rounded-lg px-3 py-2 text-sm" />
        <input required type="email" placeholder="Email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className="border rounded-lg px-3 py-2 text-sm" />
        <input required type="password" placeholder="Password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} className="border rounded-lg px-3 py-2 text-sm" />
        <select value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })} className="border rounded-lg px-3 py-2 text-sm">
          <option value="admin">Admin</option>
          <option value="management">Management</option>
          <option value="operator">Monitoring Operator</option>
          <option value="teacher">Teacher</option>
        </select>
        <button className="bg-blue-600 text-white rounded-lg px-4 py-2 text-sm font-medium">Create User</button>
      </form>
      <div className="bg-white rounded-xl border overflow-hidden">
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-50 border-b"><tr><th className="p-3">Name</th><th className="p-3">Email</th><th className="p-3">Role</th></tr></thead>
          <tbody className="divide-y">{users.map((u) => <tr key={u.id}><td className="p-3 font-medium">{u.full_name}</td><td className="p-3">{u.email}</td><td className="p-3 uppercase">{u.role}</td></tr>)}</tbody>
        </table>
      </div>
    </div>
  );
}