import * as Tabs from "@radix-ui/react-tabs";

export function UITabs(props: Tabs.TabsProps) {
  return <Tabs.Root {...props} />;
}
export const TabsList = (p: Tabs.TabsListProps) => (
  <Tabs.List
    className="inline-flex gap-2 rounded-xl bg-neutral-100 p-1 dark:bg-neutral-800"
    {...p}
  />
);
export const TabsTrigger = (p: Tabs.TabsTriggerProps) => (
  <Tabs.Trigger
    className="px-3 py-1.5 text-sm rounded-lg text-neutral-700 dark:text-neutral-200
               data-[state=active]:bg-white dark:data-[state=active]:bg-neutral-900
               data-[state=active]:shadow"
    {...p}
  />
);
export const TabsContent = (p: Tabs.TabsContentProps) => (
  <Tabs.Content className="mt-4" {...p} />
);
