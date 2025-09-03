import { useMemo, useState } from "react";
import Card from "./ui/Card";
import Button from "./ui/button";
import { Textarea } from "./ui/Textarea";
import SqlBlock from "./SqlBlock";
import ResultTable from "./ResultTable";
import { generate } from "../lib/api";
import type { GenerateResponse } from "../lib/api";
import { Toaster, toast } from "sonner";
import { Sparkles } from "lucide-react";

export default function QueryCard({ schemaId }: { schemaId?: string }) {
  const [question, setQuestion] = useState("");
  const [dialect, setDialect] = useState<"duckdb" | "postgres" | "mysql" | "sqlite">("duckdb");
  const [busy, setBusy] = useState(false);
  const [resp, setResp] = useState<GenerateResponse | null>(null);

  const canAsk = useMemo(() => question.trim().length > 0 && !!schemaId, [question, schemaId]);

  const ask = async () => {
    setResp(null);
    try {
      setBusy(true);
      const data = await generate({ question, schema_id: schemaId, dialect });
      setResp(data);
      toast.success("Query generated!");
      const history = JSON.parse(localStorage.getItem("history") || "[]");
      history.unshift({ ts: Date.now(), question, ...data });
      localStorage.setItem("history", JSON.stringify(history.slice(0, 50)));
    } catch (e: any) {
      toast.error(e?.response?.data?.detail ?? e.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <Card className="card-fill">
      <div className="flex items-center justify-between">
        <h2 className="h2">Ask a question</h2>
        <span className="badge">
          dialect:
          <select
            className="input !py-1 !px-2 !h-7 ml-2"
            value={dialect}
            onChange={(e) => setDialect(e.target.value as any)}
          >
            <option value="duckdb">duckdb</option>
            <option value="postgres">postgres</option>
            <option value="mysql">mysql</option>
            <option value="sqlite">sqlite</option>
          </select>
        </span>
      </div>

      <Textarea
        placeholder={schemaId ? "e.g., Top 5 customers by total order amount in 2024…" : "Upload schema first…"}
        value={question}
        onChange={(e) => setQuestion(e.target.value)}
      />

      <div className="flex gap-3">
        <Button onClick={ask} disabled={!canAsk || busy}>
          {busy ? "Thinking…" : <><Sparkles className="h-4 w-4 mr-2" /> Generate SQL</>}
        </Button>
        <Button variant="outline" onClick={() => { setQuestion(""); setResp(null); }}>
          Clear
        </Button>
      </div>

      {resp && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center gap-2">
            <span className="badge">confidence: {Math.round(resp.confidence * 100)}%</span>
            <span className="badge">why: {resp.why}</span>
          </div>
          <SqlBlock sql={resp.sql} />
          {resp.alternates?.length > 0 && (
            <div className="space-y-2">
              <div className="text-sm font-semibold text-neutral-800 dark:text-neutral-200">Alternates</div>
              {resp.alternates.map((a, i) => (<SqlBlock key={i} sql={a} small />))}
            </div>
          )}
          <ResultTable columns={resp.columns} rows={resp.preview} />
        </div>
      )}

      <Toaster richColors position="top-right" />
    </Card>
  );
}
