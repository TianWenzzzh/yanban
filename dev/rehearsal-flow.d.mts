export type RetryOptions = { timeoutMs?: number; retryMs?: number }
export type CheckboxLocator = {
  count(): Promise<number>
  nth(index: number): CheckboxLocator
  isEnabled(): Promise<boolean>
  isChecked(): Promise<boolean>
  click(options?: { timeout?: number }): Promise<void>
}
export type MatrixLocator = { getByRole(role: 'checkbox'): CheckboxLocator }
export type CompareLocator = {
  isEnabled(): Promise<boolean>
  click(options?: { timeout?: number }): Promise<void>
  count(): Promise<number>
  getByRole(role: string, options?: { name?: string; exact?: boolean }): CompareLocator
  filter(options: { hasText: string }): CompareLocator
  waitFor(options?: { timeout?: number }): Promise<void>
  allInnerTexts(): Promise<string[]>
}
export type CompareMatrixLocator = { getByRole(role: string, options?: { name?: string; exact?: boolean }): CompareLocator }
export type CompareResponse = {
  url(): string
  request(): { method(): string }
  status(): number
  json(): Promise<{ requestId?: string; matrix?: unknown } | null>
}
export type ComparePage = {
  waitForResponse(
    predicate: (response: CompareResponse) => boolean,
    options?: { timeout?: number },
  ): Promise<CompareResponse>
}
export type CompareRoundEvidence = {
  round: number
  startedAt: string
  finishedAt: string
  status: number
  requestId: string
  matrix: unknown
  receipt: string[]
}
export function waitUntilEnabled(locator: { isEnabled(): Promise<boolean> }, options?: RetryOptions): Promise<void>
export function pickComparePapers(matrix: MatrixLocator, wanted?: number, options?: RetryOptions): Promise<number>
export function captureCompareRound(
  page: ComparePage,
  matrix: CompareMatrixLocator,
  round: number,
  options?: RetryOptions,
): Promise<CompareRoundEvidence>
