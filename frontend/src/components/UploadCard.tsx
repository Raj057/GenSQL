import { useRef, useState } from "react";
import Card from "./ui/Card";
import Button from "./ui/button";
import { Input } from "./ui/Input";
import { registerCsv } from "../lib/api";
import { Toaster, toast } from "sonner";
import { Upload } from "lucide-react";

export default function UploadCard({ onSchemaId }: { onSchemaId: (id: string) => void }) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [files, setFiles] = useState<File[]>([]);
  const [busy, setBusy] = useState(false);

  return (
    <Card className="card-fill">
      <div className="flex items-center justify-between">
        <h2 className="h2">Register CSVs</h2>
        <Button variant="outline" onClick={() => inputRef.current?.click()} disabled={busy}>
          <Upload className="h-4 w-4 mr-2" /> Choose files
        </Button>
        <Input
          ref={inputRef}
          type="file"
          accept=".csv,text/csv"
          multiple
          className="hidden"
          onChange={(e) => setFiles(Array.from(e.target.files || []))}
        />
      </div>

      {files.length > 0 && (
        <div className="text-sm text-neutral-700 dark:text-neutral-300">
          Selected: {files.map((f) => f.name).join(", ")}
        </div>
      )}

      <div className="flex gap-3">
        <Button
          onClick={async () => {
            try {
              setBusy(true);
              toast.info("Uploading & indexing…");
              const res = await registerCsv(files);
              localStorage.setItem("schema_id", res.schema_id);
              onSchemaId(res.schema_id);
              toast.success(`Registered ✓ schema_id: ${res.schema_id}`);
            } catch (e: any) {
              toast.error(e?.response?.data?.detail ?? e.message);
            } finally {
              setBusy(false);
            }
          }}
          disabled={busy || files.length === 0}
        >
          Register
        </Button>
        <Button
          variant="outline"
          onClick={() => {
            setFiles([]);
            if (inputRef.current) inputRef.current.value = "";
          }}
          disabled={busy}
        >
          Reset
        </Button>
      </div>

      <Toaster richColors position="top-right" />
    </Card>
  );
}
