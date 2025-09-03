import { useEffect, useState } from "react";
import { UITabs as Tabs, TabsList, TabsTrigger, TabsContent } from "./components/ui/Tabs";
import UploadCard from "./components/UploadCard";
import QueryCard from "./components/QueryCard";
import HistoryCard from "./components/HistoryCard";
import ModeToggle from "./components/ui/ModeToggle";
import { API_BASE } from "./lib/api";
import SchemaBrowser from "./components/SchemaBrowser";

// ...

export default function App() {
  const [schemaId, setSchemaId] = useState<string | undefined>(undefined);

  useEffect(() => {
    const saved = localStorage.getItem("schema_id") || "";
    if (saved) setSchemaId(saved);
  }, []);

  return (
    <div className="container max-w-6xl py-6 space-y-6">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div className="space-y-1">
          <h1 className="text-2xl font-bold">Text → SQL</h1>
          <div className="text-xs text-neutral-600 dark:text-neutral-300">
            Backend: <code>{API_BASE}</code>
          </div>
        </div>
        <div className="flex items-center gap-3">
          {schemaId ? (
            <span className="badge">schema_id: {schemaId}</span>
          ) : (
            <span className="badge">no schema registered</span>
          )}
          <ModeToggle />
        </div>
      </header>

      <Tabs defaultValue="query">
        <TabsList>
          <TabsTrigger value="query">Query</TabsTrigger>
          <TabsTrigger value="schema">Schema</TabsTrigger>
          <TabsTrigger value="history">History</TabsTrigger>
        </TabsList>

        <TabsContent value="query">
          {/* Equal-height columns on lg+; stack on mobile */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 items-stretch">
            <div className="h-full">
              <UploadCard onSchemaId={setSchemaId} />
            </div>
            <div className="h-full">
              <QueryCard schemaId={schemaId} />
            </div>
          </div>
        </TabsContent>

        <TabsContent value="schema">
          <SchemaBrowser schemaId={schemaId} />
        </TabsContent>


        <TabsContent value="history">
          <HistoryCard />
        </TabsContent>
      </Tabs>
    </div>
  );
}
