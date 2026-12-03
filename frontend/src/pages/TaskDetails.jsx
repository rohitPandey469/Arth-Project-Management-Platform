import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useAuth } from "../AuthContext";
import { api, errorMessage } from "../api";
import Loading from "../components/Loading";
import { StatusPill } from "../components/TaskCard";

export default function TaskDetails() {
  const { taskId } = useParams();
  const { user } = useAuth();
  const navigate = useNavigate();
  const [task, setTask] = useState(null);
  const [project, setProject] = useState(null);
  const [members, setMembers] = useState([]);
  const [form, setForm] = useState({});
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  const load = useCallback(async () => {
    const { data } = await api.get(`/tasks/${taskId}`);
    const [projectResponse, membersResponse] = await Promise.all([
      api.get(`/projects/${data.project_id}`),
      api.get(`/projects/${data.project_id}/members`),
    ]);
    setTask(data);
    setProject(projectResponse.data);
    setMembers(membersResponse.data);
    setForm({
      title: data.title,
      description: data.description,
      assignee_id: data.assignee_id || "",
      priority: data.priority,
      status: data.status,
      due_date: data.due_date ? data.due_date.slice(0, 10) : "",
    });
  }, [taskId]);

  useEffect(() => { load().catch((e) => setError(errorMessage(e))).finally(() => setLoading(false)); }, [load]);
  const canEdit = task && (task.created_by_id === user?.id || task.assignee_id === user?.id);

  async function save(event) {
    event.preventDefault();
    setSaving(true);
    setError("");
    try {
      const payload = {
        ...form,
        assignee_id: form.assignee_id ? Number(form.assignee_id) : null,
        due_date: form.due_date ? new Date(form.due_date).toISOString() : null,
      };
      await api.patch(`/tasks/${taskId}`, payload);
      await load();
    } catch (requestError) { setError(errorMessage(requestError)); }
    finally { setSaving(false); }
  }

  async function deleteTask() {
    if (!window.confirm("Delete this Todo task?")) return;
    try {
      await api.delete(`/tasks/${taskId}`);
      navigate(`/projects/${task.project_id}`);
    } catch (requestError) { setError(errorMessage(requestError)); }
  }

  if (loading) return <Loading label="Opening task" />;
  if (!task) return <div className="page-stack"><div className="alert error-alert">{error || "Task could not be found."}</div><Link to="/tasks" className="text-link">← Back to tasks</Link></div>;
  return (
    <div className="page-stack task-detail-page">
      <div className="back-link"><Link to={`/projects/${task.project_id}`}>← {project?.name || "Project"}</Link><span>/</span><span>Task details</span></div>
      {error && <div className="alert error-alert">{error}</div>}
      <div className="task-detail-layout">
        <section className="section-panel task-detail-main">
          <div className="section-heading"><h1>{task.title}</h1><StatusPill status={task.status} /></div>
          <form className="task-edit-form" onSubmit={save}>
            <label>Title<input required disabled={!canEdit} maxLength={180} value={form.title || ""} onChange={(e) => setForm({ ...form, title: e.target.value })} /></label>
            <label>Description<textarea rows="6" disabled={!canEdit} value={form.description || ""} onChange={(e) => setForm({ ...form, description: e.target.value })} /></label>
            <div className="form-grid"><label>Status<select disabled={!canEdit} value={form.status || "Todo"} onChange={(e) => setForm({ ...form, status: e.target.value })}><option>Todo</option><option>In Progress</option><option>Completed</option></select></label><label>Priority<select disabled={!canEdit} value={form.priority || "Medium"} onChange={(e) => setForm({ ...form, priority: e.target.value })}><option>Low</option><option>Medium</option><option>High</option></select></label><label>Assignee<select disabled={!canEdit} value={form.assignee_id || ""} onChange={(e) => setForm({ ...form, assignee_id: e.target.value })}><option value="">Unassigned</option>{members.map((member) => <option value={member.id} key={member.id}>{member.name}</option>)}</select></label><label>Due date<input type="date" disabled={!canEdit} value={form.due_date || ""} onChange={(e) => setForm({ ...form, due_date: e.target.value })} /></label></div>
            {canEdit && <div className="form-actions task-form-actions"><button className="button button-primary" disabled={saving}>{saving ? "Saving…" : "Save changes"}</button></div>}
          </form>
        </section>
        <aside className="section-panel task-meta-panel"><span className="eyebrow">TASK DETAILS</span><div className="meta-item"><small>Project</small><Link to={`/projects/${task.project_id}`}>{project?.name || `Project ${task.project_id}`}</Link></div><div className="meta-item"><small>Created by</small><span>{members.find((member) => member.id === task.created_by_id)?.name || `Member #${task.created_by_id}`}</span></div><div className="meta-item"><small>Assigned to</small><span>{members.find((member) => member.id === task.assignee_id)?.name || "Unassigned"}</span></div><div className="meta-item"><small>Created</small><span>{new Date(task.created_at).toLocaleString()}</span></div><div className="meta-item"><small>Last updated</small><span>{new Date(task.updated_at).toLocaleString()}</span></div>{project?.owner_id === user?.id && task.status === "Todo" && <button className="button button-danger button-full delete-task-button" onClick={deleteTask}>Delete Todo task</button>}</aside>
      </div>
    </div>
  );
}
