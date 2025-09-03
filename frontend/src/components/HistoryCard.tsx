import { useState, useEffect } from "react";
import Card from "./ui/Card";
import Button from "./ui/button";
import SqlBlock from "./SqlBlock";
import ResultTable from "./ResultTable";

interface HistoryItem {
  ts: number;
  question: string;
  sql: string;
  preview?: any[][];
  columns?: string[];
  why?: string;
  confidence?: number;
}

export default function HistoryCard() {
  const [history, setHistory] = useState<HistoryItem[]>([]);

  useEffect(() => {
    const saved = localStorage.getItem("history");
    if (saved) {
      try {
        setHistory(JSON.parse(saved));
      } catch {
        setHistory([]);
      }
    }
  }, []);

  const clearHistory = () => {
    localStorage.removeItem("history");
    setHistory([]);
  };

  return (
    <Card className="card-fill">
      <div className="flex items-center justify-between">
        <h2 className="h2">Query History</h2>
        {history.length > 0 && (
          <Button variant="outline" onClick={clearHistory}>
            Clear All
          </Button>
        )}
      </div>

      {history.length === 0 ? (
        <div className="text-sm text-neutral-600 dark:text-neutral-300">
          No queries yet. Generate a SQL query to see history here.
        </div>
      ) : (
        <div className="flex flex-col gap-6">
          {history.map((item, idx) => (
            <div
              key={idx}
              className="p-4 rounded-xl border border-neutral-200 dark:border-neutral-800 bg-neutral-50 dark:bg-neutral-900/50 space-y-3"
            >
              <div className="flex flex-wrap justify-between items-center gap-2">
                <div className="text-sm text-neutral-700 dark:text-neutral-200 font-medium">
                  {new Date(item.ts).toLocaleString()}
                </div>
                {item.confidence !== undefined && (
                  <span className="badge">
                    {Math.round(item.confidence * 100)}% confidence
                  </span>
                )}
              </div>

              <div className="text-sm font-semibold text-neutral-900 dark:text-neutral-100">
                {item.question}
              </div>

              {item.sql && <SqlBlock sql={item.sql} />}

              {item.why && (
                <div className="text-xs text-neutral-500 dark:text-neutral-400">
                  {item.why}
                </div>
              )}

              {item.preview && item.columns && (
                <ResultTable columns={item.columns} rows={item.preview} />
              )}
            </div>
          ))}
        </div>
      )}
    </Card>
  );
}
