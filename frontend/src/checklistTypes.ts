export type ChecklistItem = { id: string; text: string; source: string; completed: boolean }
export type ChecklistContent = { title: string; instructions: string; items: ChecklistItem[] }
export type Checklist = ChecklistContent & {
  id: string; revision: number; created_at: string; updated_at: string
  generation?: { model: string; request_id: string; elapsed_ms: number; prompt_tokens: number | null; completion_tokens: number | null; omitted_items?: number }
}
export type ChecklistSummary = { id: string; title: string; item_count: number; completed_count: number; updated_at: string }
export type ChecklistPage = { checklists: ChecklistSummary[]; next_offset: number | null }
export type ChecklistProps = {
  csrf: string
  onSessionEnded: () => void
  onDirtyChange: (dirty: boolean) => void
}

export function contentOf(checklist: Checklist): ChecklistContent {
  return { title: checklist.title, instructions: checklist.instructions, items: checklist.items.map((item) => ({ ...item })) }
}
