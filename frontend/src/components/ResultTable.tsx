type Props = { columns: string[]; rows: any[][] };

export default function ResultTable({ columns, rows }: Props) {
  if (!columns?.length) return null;
  return (
    <div className="card">
      <div className="text-sm font-semibold mb-2">Preview ({rows?.length ?? 0} rows)</div>
      <div className="overflow-auto">
        <table className="table">
          <thead>
            <tr>{columns.map((c) => (<th key={c}>{c}</th>))}</tr>
          </thead>
          <tbody>
            {rows?.map((r, i) => (
              <tr key={i}>
                {r.map((v, j) => (<td key={j}>{String(v)}</td>))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
