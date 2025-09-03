import axios from "axios";

export const API_BASE =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

export const api = axios.create({ baseURL: API_BASE, timeout: 60000 });

export type RegisterCsvResponse = { schema_id: string };

export type GenerateBody = {
  question: string;
  schema_id?: string;
  dialect?: "duckdb" | "postgres" | "mysql" | "sqlite";
};

export type GenerateResponse = {
  sql: string;
  why: string;
  confidence: number;
  alternates: string[];
  preview: any[][];
  columns: string[];
};

export async function registerCsv(files: File[]): Promise<RegisterCsvResponse> {
  const form = new FormData();
  for (const f of files) form.append("files", f, f.name);

  // ❌ remove custom headers; let Axios/browser set them
  const { data } = await api.post<RegisterCsvResponse>("/register/csv", form);
  return data;
}

export async function generate(body: GenerateBody): Promise<GenerateResponse> {
  const { data } = await api.post<GenerateResponse>("/generate", {
    question: body.question,
    schema_id: body.schema_id,
    dialect: body.dialect ?? "duckdb",
  });
  return data;
}

export type SchemaDoc = {
  tables: {
    [tableName: string]: {
      columns: { name: string; type?: string }[];
    };
  };
};

export async function fetchSchema(schema_id: string): Promise<SchemaDoc> {
  const { data } = await api.get<SchemaDoc>(`/schema/${schema_id}`);
  return data;
}

export async function fetchTables(schema_id: string): Promise<string[]> {
  const { data } = await api.get<string[]>(`/schema/${schema_id}/tables`);
  return data;
}

export async function fetchTablePreview(schema_id: string, table: string, limit = 20): Promise<{
  columns: string[];
  rows: any[][];
  limit: number;
  table: string;
}> {
  const { data } = await api.get(`/schema/${schema_id}/preview/${encodeURIComponent(table)}`, {
    params: { limit },
  });
  return data;
}

