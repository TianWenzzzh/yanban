export function summarizeEvidence(evidence: {
  scenarios?: Array<{ name: string; status?: string }>
  failures?: Array<{ name: string }>
} | null | undefined): { passed: number; total: number }
