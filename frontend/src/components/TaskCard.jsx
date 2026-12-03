import { Link } from "react-router-dom";

export function StatusPill({ status }) {
  const cls = status === "Completed" ? "complete" : status === "In Progress" ? "progress" : "todo";
  return <span className={`pill status-pill ${cls}`}><i />{status}</span>;
}

export default function TaskCard({ task, projectName }) {
  return (
    <Link to={`/tasks/${task.id}`} className="task-card">
      <div className="task-card-top"><StatusPill status={task.status} /><span className={`priority priority-${task.priority.toLowerCase()}`}>{task.priority}</span></div>
      <strong>{task.title}</strong>
      <p>{task.description || "No description provided."}</p>
      <div className="task-card-bottom"><span>{projectName || `Project #${task.project_id}`}</span><span>{task.due_date ? new Date(task.due_date).toLocaleDateString() : "No due date"}</span></div>
    </Link>
  );
}
