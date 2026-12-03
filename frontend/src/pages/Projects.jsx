import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, errorMessage } from "../api";
import Loading from "../components/Loading";

export default function Projects() {
  const [projects, setProjects] = useState([]);
  const [form, setForm] = useState({ name: "", description: "" });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [showForm, setShowForm] = useState(false);

  async function loadProjects() {
    const { data } = await api.get("/projects");
    setProjects(data);
  }
  useEffect(() => { loadProjects().catch((e) => setError(errorMessage(e))).finally(() => setLoading(false)); }, []);

  async function createProject(event) {
    event.preventDefault();
    setError("");
    setSaving(true);
    try {
      await api.post("/projects", form);
      setForm({ name: "", description: "" });
      setShowForm(false);
      await loadProjects();
    } catch (requestError) {
      setError(errorMessage(requestError));
    } finally {
      setSaving(false);
    }
  }

  if (loading) return <Loading label="Loading projects" />;
  return (
    <div className="page-stack">
      <div className="page-heading"><div><h1>Projects ({projects.length})</h1><p>Projects you own or have been added to.</p></div><button className="button button-primary" onClick={() => setShowForm(!showForm)}>New project</button></div>
      {error && <div className="alert error-alert">{error}</div>}
      {showForm && <form className="form-card create-project-form" onSubmit={createProject}><div className="form-card-heading"><h2>Create a project</h2><button type="button" className="icon-button" aria-label="Close form" onClick={() => setShowForm(false)}>×</button></div><label>Project name<input autoFocus required maxLength={120} placeholder="e.g. Website refresh" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></label><label>Description<textarea rows="3" maxLength={5000} placeholder="Optional description" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} /></label><div className="form-actions"><button type="button" className="button button-quiet" onClick={() => setShowForm(false)}>Cancel</button><button className="button button-primary" disabled={saving}>{saving ? "Creating…" : "Create project"}</button></div></form>}
      {projects.length ? <div className="projects-grid">{projects.map((project) => <Link key={project.id} to={`/projects/${project.id}`} className="project-card"><div className="project-card-body"><div className="project-card-meta"><span>Created {new Date(project.created_at).toLocaleDateString()}</span></div><h2>{project.name}</h2><p>{project.description || "No description"}</p><div className="project-card-footer"><span>Owner: {project.owner_name}</span><span>{project.member_count} members</span><span>{project.task_count} tasks</span></div></div></Link>)}</div> : !showForm && <div className="empty-state large-empty"><strong>No projects yet</strong><p>Create a project, then add team members and tasks.</p><button className="button button-primary" onClick={() => setShowForm(true)}>Create project</button></div>}
    </div>
  );
}
