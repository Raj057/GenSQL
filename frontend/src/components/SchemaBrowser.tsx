import { useEffect, useState } from "react";
import Card from "./ui/Card";
import Button from "./ui/button";
import ResultTable from "./ResultTable";
import { fetchSchema, fetchTables, fetchTablePreview, type SchemaDoc } from "../lib/api";

export default function SchemaBrowser({ schemaId }: { schemaId?: string }) {
  const [tables, setTables] = useState<string[]>([]);
  const [schema, setSchema] = useState<SchemaDoc | null>(null);
  const [selected, setSelected] = useState<string | null>(null);
  const [preview, setPreview] = useState<{ columns: string[]; rows: any[][] } | null>(null);
  const [limit, setLimit] = useState(20);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    (async () => {
      setErr(null);
      setPreview(null);
      setSelected(null);
      setSchema(null);
      setTables([]);
      if (!schemaId) return;
      try {
        const [doc, tnames] = await Promise.all([fetchSchema(schemaId), fetchTables(schemaId)]);
        setSchema(doc);
        setTables(tnames);
      } catch (e: any) {
        setErr(e?.response?.data?.detail ?? e.message);
      }
    })();
  }, [schemaId]);

  const loadPreview = async (t: string) => {
    if (!schemaId) return;
    setBusy(true);
    setErr(null);
    try {
      const data = await fetchTablePreview(schemaId, t, limit);
      setPreview({ columns: data.columns, rows: data.rows });
      setSelected(t);
    } catch (e: any) {
      setErr(e?.response?.data?.detail ?? e.message);
      setPreview(null);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
      {/* Left: tables list */}
      <Card className="card-fill">
        <div className="flex items-center justify-between">
          <h2 className="h2">Tables</h2>
          <div className="badge">{schemaId ? `schema_id: ${schemaId}` : "no schema"}</div>
        </div>
        {err && <div className="text-sm text-red-600 dark:text-red-400">{err}</div>}
        {tables.length === 0 ? (
          <div className="text-sm text-neutral-600 dark:text-neutral-300">No tables yet. Upload CSVs.</div>
        ) : (
          <ul className="space-y-2">
            {tables.map((t) => (
              <li key={t}>
                <button
                  className={`w-full text-left px-3 py-2 rounded-lg border text-sm
                              ${selected === t
                                ? "bg-neutral-200 dark:bg-neutral-800 border-neutral-300 dark:border-neutral-700"
                                : "bg-neutral-50 dark:bg-neutral-900/40 border-neutral-200 dark:border-neutral-800 hover:bg-neutral-100 dark:hover:bg-neutral-800"}`}
                  onClick={() => loadPreview(t)}
                >
                  {t}
                </button>
              </li>
            ))}
          </ul>
        )}
      </Card>

      {/* Right: columns & preview */}
      <div className="lg:col-span-2 space-y-6">
        <Card className="card-fill">
          <div className="flex items-center justify-between">
            <h2 className="h2">Columns</h2>
            <div className="flex items-center gap-2">
              <span className="badge">limit</span>
              <input
                type="number"
                className="input !w-24 !py-1 !h-8"
                min={1}
                value={limit}
                onChange={(e) => setLimit(Math.max(1, parseInt(e.target.value || "1", 10)))}
              />
              <Button variant="outline" onClick={() => selected && loadPreview(selected)} disabled={!selected || busy}>
                Refresh
              </Button>
            </div>
          </div>

          {selected && schema?.tables?.[selected] ? (
            <div className="space-y-2">
              <div className="text-sm text-neutral-700 dark:text-neutral-300">
                <span className="font-medium">{selected}</span> — {schema.tables[selected].columns.length} columns
              </div>
              <div className="overflow-auto rounded-xl border border-neutral-200 dark:border-neutral-800">
                <table className="table">
                  <thead>
                    <tr>
                      <th>Name</th>
                      <th>Type</th>
                    </tr>
                  </thead>
                  <tbody>
                    {schema.tables[selected].columns.map((c, i) => (
                      <tr key={i}>
                        <td>{c.name}</td>
                        <td>{c.type ?? ""}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          ) : (
            <div className="text-sm text-neutral-600 dark:text-neutral-300">Select a table to see columns.</div>
          )}
        </Card>

        <Card className="card-fill">
          <h2 className="h2">Preview</h2>
          {busy && <div className="text-sm">Loading…</div>}
          {!busy && preview && <ResultTable columns={preview.columns} rows={preview.rows} />}
          {!busy && !preview && (
            <div className="text-sm text-neutral-600 dark:text-neutral-300">
              Select a table to see a data sample.
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
