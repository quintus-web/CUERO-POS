import { useQuery } from "@tanstack/react-query";
import { api } from "../api";

export default function AuditReports() {
  const { data, isLoading, isError } = useQuery({ queryKey: ["auditLogs"], queryFn: api.auditLogs });
  const logs = data?.results || data || [];
  return <div className="space-y-4">
    <h1 className="text-2xl">Audit Reports</h1>
    <div className="card overflow-x-auto"><table className="table">
      <thead><tr><th>Date</th><th>Staff member</th><th>Action</th><th>Record</th><th>Correction reason</th></tr></thead>
      <tbody>
        {isLoading && <tr><td colSpan={5}>Loading audit history…</td></tr>}
        {isError && <tr><td colSpan={5}>Audit history could not be loaded.</td></tr>}
        {!isLoading && !isError && logs.map((log: any) => <tr key={log.id}>
          <td>{new Date(log.created_at).toLocaleString()}</td><td>{log.user_name || "System"}</td>
          <td>{log.action}</td><td>{log.model_name} #{log.object_id}</td>
          <td>{log.details?.reason || "—"}</td>
        </tr>)}
      </tbody>
    </table></div>
  </div>;
}
