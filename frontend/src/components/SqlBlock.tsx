export default function SqlBlock({ sql, small = false }: { sql: string; small?: boolean }) {
  return (
    <div className={`code ${small ? "text-xs" : ""}`}>
      <pre>{sql}</pre>
    </div>
  );
}
