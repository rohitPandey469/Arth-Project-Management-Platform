import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useAuth } from "../AuthContext";
import { api, errorMessage } from "../api";
import Loading from "../components/Loading";
import TaskCard from "../components/TaskCard";

export default function ProjectDetails() {
  const { projectId } = useParams();
  const { user } = useAuth();
  const navigate = useNavigate();
  const [project, setProject] = useState(null);
  const [members, setMembers] = useState([]);
  const [tasks, setTasks] = useState([]);
  const [memberEmail, setMemberEmail] = useState("");
  const [taskForm, setTaskForm] = useState({ title: "", description: "", assignee_id: "", priority: "Medium", due_date: "" });
  const [projectDraft, setProjectDraft] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [editing, setEditing] = useState(false);
  const [showTaskForm, setShowTaskForm] = useState(false);

  const load = useCallback(async () => {
    const [projectResponse, memberResponse, taskResponse] = await Promise.all([
      api.get(`/projects/${projectId}`),
      api.get(`/projects/${projectId}/members`),
      api.get(`/projects/${projectId}/tasks`),
    ]);
    setProject(projectResponse.data);
    setMembers(memberResponse.data);
    setTasks(taskResponse.data);
  }, [projectId]);

  useEffect(() => { load().catch((e) => setError(errorMessage(e))).finally(() => setLoading(false)); }, [load]);
  const isOwner = project?.owner_id === user?.id;

  async function addMember(event) {
    event.preventDefault();
    setError("");
    try {
      await api.post(`/projects/${projectId}/members`, { email: memberEmail });
      setMemberEmail("");
      await load();
    } catch (requestError) { setError(errorMessage(requestError)); }
  }

  async function removeMember(id) {
    setError("");
    try {
      await api.delete(`/projects/${projectId}/members/${id}`);
      await load();
    } catch (requestError) { setError(errorMessage(requestError)); }
  }

  async function createTask(event) {
    event.preventDefault();
    setError("");
    setSaving(true);
    const payload = {
      ...taskForm,
      assignee_id: taskForm.assignee_id ? Number(taskForm.assignee_id) : null,
      due_date: taskForm.due_date ? new Date(taskForm.due_date).toISOString() : null,
    };
    try {
      await api.post(`/projects/${projectId}/tasks`, payload);
      setTaskForm({ title: "", description: "", assignee_id: "", priority: "Medium", due_date: "" });
      setShowTaskForm(false);
      await load();
    } catch (requestError) { setError(errorMessage(requestError)); }
    finally { setSaving(false); }
  }

  async function updateProject(event) {
    event.preventDefault();
    setError("");
    try {
      await api.put(`/projects/${projectId}`, projectDraft);
      setEditing(false);
      setProjectDraft(null);
      await load();
    } catch (requestError) { setError(errorMessage(requestError)); }
  }

  async function deleteProject() {
    if (!window.confirm("Delete this project and all its tasks? This cannot be undone.")) return;
    try {
      await api.delete(`/projects/${projectId}`);
      navigate("/projects");
    } catch (requestError) { setError(errorMessage(requestError)); }
  }

  if (loading) return <Loading label="Opening project" />;
  if (!project) return <div className="page-stack"><div className="alert error-alert">{error || "Project could not be found."}</div><Link to="/projects" className="text-link">← Back to projects</Link></div>;

  return (
    <div className="page-stack">
      <div className="back-link"><Link to="/projects">← All projects</Link><span>/</span><span>{project.name}</span></div>
      {error && <div className="alert error-alert">{error}</div>}
      <section className="project-hero">
        <div className="project-hero-mark">{project.name.slice(0, 1).toUpperCase()}</div>
        <div className="project-hero-copy">{editing ? <form className="inline-edit" onSubmit={updateProject}><input aria-label="Project name" required value={projectDraft.name} onChange={(e) => setProjectDraft({ ...projectDraft, name: e.target.value })} /><textarea aria-label="Project description" value={projectDraft.description} onChange={(e) => setProjectDraft({ ...projectDraft, description: e.target.value })} /><button className="button button-primary">Save changes</button><button type="button" className="button button-quiet" onClick={() => { setEditing(false); setProjectDraft(null); }}>Cancel</button></form> : <><h1>{project.name}</h1><p>{project.description || "No description"}</p></>}</div>
        {isOwner && !editing && <div className="project-owner-actions"><button className="button button-secondary" onClick={() => { setProjectDraft({ name: project.name, description: project.description }); setEditing(true); }}>Edit project</button><button className="button button-quiet danger-text" onClick={deleteProject}>Delete</button></div>}
      </section>
      <div className="project-metrics"><span>Owner <strong>{project.owner_name}</strong></span><span><strong>{members.length}</strong> members</span><span><strong>{tasks.length}</strong> tasks</span><span><strong>{tasks.filter((task) => task.status === "Completed").length}</strong> completed</span><span className="project-created">Created {new Date(project.created_at).toLocaleDateString()}</span></div>
      <section className="project-detail-grid">
        <div className="section-panel project-task-section">
          <div className="section-heading"><h2>Tasks ({tasks.length})</h2><button className="button button-primary" onClick={() => setShowTaskForm(!showTaskForm)}>Add task</button></div>
          {showTaskForm && <form className="task-create-form" onSubmit={createTask}><label>Task title<input required maxLength={180} placeholder="What needs to get done?" value={taskForm.title} onChange={(e) => setTaskForm({ ...taskForm, title: e.target.value })} /></label><label>Description<textarea rows="2" required placeholder="Add a little context…" value={taskForm.description} onChange={(e) => setTaskForm({ ...taskForm, description: e.target.value })} /></label><div className="form-grid"><label>Assignee<select value={taskForm.assignee_id} onChange={(e) => setTaskForm({ ...taskForm, assignee_id: e.target.value })}><option value="">Unassigned</option>{members.map((member) => <option value={member.id} key={member.id}>{member.name}</option>)}</select></label><label>Priority<select value={taskForm.priority} onChange={(e) => setTaskForm({ ...taskForm, priority: e.target.value })}><option>Low</option><option>Medium</option><option>High</option></select></label><label>Due date<input type="date" value={taskForm.due_date} onChange={(e) => setTaskForm({ ...taskForm, due_date: e.target.value })} /></label></div><div className="form-actions"><button type="button" className="button button-quiet" onClick={() => setShowTaskForm(false)}>Cancel</button><button className="button button-primary" disabled={saving}>{saving ? "Adding…" : "Create task"}</button></div></form>}
          {tasks.length ? <div className="task-card-grid">{tasks.map((task) => <TaskCard task={task} key={task.id} projectName={project.name} />)}</div> : <div className="small-empty">No tasks here yet. Start with one clear next step.</div>}
        </div>
        <aside className="section-panel member-panel"><div className="section-heading"><h2>Members ({members.length})</h2></div>
          <div className="member-list">{members.map((member, index) => <div className="member-row" key={member.id}><span className={`avatar member-avatar member-${index % 4}`}>{member.name.slice(0, 1).toUpperCase()}</span><div><strong>{member.name}</strong><small>{member.id === project.owner_id ? "Project owner" : member.email}</small></div>{isOwner && member.id !== project.owner_id && <button className="icon-button remove-member" title={`Remove ${member.name}`} onClick={() => removeMember(member.id)}>×</button>}</div>)}</div>
          {isOwner && <form className="add-member-form" onSubmit={addMember}><label>Add a member<input type="email" required placeholder="member@example.com" value={memberEmail} onChange={(e) => setMemberEmail(e.target.value)} /></label><button className="button button-secondary button-full">Add member</button><small>The person must already have an account.</small></form>}
        </aside>
      </section>
    </div>
  );
}
