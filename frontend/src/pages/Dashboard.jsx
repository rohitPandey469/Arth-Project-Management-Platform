import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../AuthContext";
import { api, errorMessage } from "../api";
import Loading from "../components/Loading";

const cards = [
  ["total_projects", "Projects"],
  ["active_projects", "Active projects"],
  ["total_tasks", "Tasks"],
  ["completed_tasks", "Completed tasks"],
];

export default function Dashboard() {
  const { user } = useAuth();
  const [stats, setStats] = useState(null);
  const [projects, setProjects] = useState([]);
  const [tasks, setTasks] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([api.get("/dashboard/stats"), api.get("/projects"), api.get("/tasks?limit=4")])
      .then(([statsResponse, projectResponse, taskResponse]) => {
        setStats(statsResponse.data);
        setProjects(projectResponse.data.slice(0, 4));
        setTasks(taskResponse.data.items);
      })
      .catch((requestError) => setError(errorMessage(requestError)))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <Loading />;
  return (
    <div className="page-stack">
      <div className="page-heading dashboard-heading">
        <div><h1>Overview</h1><p>Welcome, {user?.name || "there"}.</p></div>
      </div>
      {error && <div className="alert error-alert">{error}</div>}
      <section className="stat-grid">
        {cards.map(([key, label]) => <article className="stat-card" key={key}><span>{label}</span><strong>{stats?.[key] ?? 0}</strong></article>)}
      </section>
      <section className="dashboard-columns">
        <div className="section-panel">
          <div className="section-heading"><h2>Recent projects</h2><Link className="text-link" to="/projects">View projects</Link></div>
          {projects.length ? <div className="project-list">{projects.map((project) => <Link className="project-row" to={`/projects/${project.id}`} key={project.id}><span className="project-row-copy"><strong>{project.name}</strong><small>{project.description || "No description"}</small></span><span className="project-row-meta">{project.task_count} tasks</span></Link>)}</div> : <div className="empty-state"><strong>No projects yet</strong><p>Create a project to get started.</p><Link className="button button-secondary" to="/projects">Go to projects</Link></div>}
        </div>
        <div className="section-panel task-panel">
          <div className="section-heading"><h2>Recent tasks</h2><Link className="text-link" to="/tasks">View tasks</Link></div>
          {tasks.length ? <div className="mini-task-list">{tasks.map((task) => <div className="mini-task" key={task.id}><span>{task.status}</span><Link to={`/tasks/${task.id}`}><strong>{task.title}</strong><small>Project #{task.project_id}</small></Link></div>)}</div> : <div className="small-empty">No tasks to show.</div>}
        </div>
      </section>
    </div>
  );
}
