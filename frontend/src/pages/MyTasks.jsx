import { useEffect, useState } from "react";
import { api, errorMessage } from "../api";
import Loading from "../components/Loading";
import TaskCard from "../components/TaskCard";

export default function MyTasks() {
  const [data, setData] = useState(null);
  const [filters, setFilters] = useState({ search: "", status: "", priority: "" });
  const [page, setPage] = useState(1);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  async function load() {
    const params = new URLSearchParams({ page, limit: 9, mine: "true" });
    Object.entries(filters).forEach(([key, value]) => value && params.set(key, value));
    const { data: result } = await api.get(`/tasks?${params}`);
    setData(result);
  }

  useEffect(() => {
    setLoading(true);
    load().catch((e) => setError(errorMessage(e))).finally(() => setLoading(false));
  }, [filters, page]);

  if (loading && !data) return <Loading label="Finding your tasks" />;
  return (
    <div className="page-stack">
      <div className="page-heading"><div><h1>My tasks ({data?.total ?? 0})</h1><p>Tasks you created or have been assigned.</p></div></div>
      {error && <div className="alert error-alert">{error}</div>}
      <section className="filter-bar"><label className="search-box"><span>⌕</span><input placeholder="Search tasks…" value={filters.search} onChange={(e) => { setFilters({ ...filters, search: e.target.value }); setPage(1); }} /></label><select aria-label="Filter by status" value={filters.status} onChange={(e) => { setFilters({ ...filters, status: e.target.value }); setPage(1); }}><option value="">All statuses</option><option>Todo</option><option>In Progress</option><option>Completed</option></select><select aria-label="Filter by priority" value={filters.priority} onChange={(e) => { setFilters({ ...filters, priority: e.target.value }); setPage(1); }}><option value="">All priorities</option><option>Low</option><option>Medium</option><option>High</option></select></section>
      {loading && data ? <Loading label="Updating tasks" /> : data?.items.length ? <div className="task-card-grid">{data.items.map((task) => <TaskCard task={task} key={task.id} />)}</div> : <div className="empty-state large-empty"><span>☷</span><strong>No tasks match this view</strong><p>Try a different search or ask a project teammate to assign work to you.</p></div>}
      {data?.total_pages > 1 && <div className="pagination"><span>Showing {(data.page - 1) * data.limit + 1}–{Math.min(data.page * data.limit, data.total)} of {data.total}</span><div><button className="button button-secondary" disabled={page <= 1} onClick={() => setPage(page - 1)}>← Previous</button><span>Page {page} of {data.total_pages}</span><button className="button button-secondary" disabled={page >= data.total_pages} onClick={() => setPage(page + 1)}>Next →</button></div></div>}
    </div>
  );
}
