import { createHandler } from './handler.ts'
import { searchAll } from './providers/search.ts'
import { fetchCitations } from './providers/citations.ts'
import { compareWithGlm, verifyWithGlm } from './providers/glm.ts'
import { createDailyQuota } from './quota.ts'
import { createQuotaStore } from './platform/quota-store.ts'
// 平台在部署时注入 _qoder/backend.mjs（禁本地创建）；本地 tsc 已排除本入口。
import { createDatabaseClient } from './_qoder/backend.mjs'

Deno.serve(createHandler({
  search: query => searchAll(query),
  compare: input => compareWithGlm(input),
  verify: (input, targets) => verifyWithGlm(input, targets),
  citations: workId => fetchCitations(workId),
  quota: createDailyQuota(createQuotaStore(createDatabaseClient())),
}))