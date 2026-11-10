import { createHandler } from './handler.ts'
import { searchAll } from './providers/search.ts'

// 线上唯一入口：只做 search 组合。
// POST /compare 的每日配额槽适配器已交付于 functions/platform/quota-store.ts
// （createQuotaStore + claimDailyQuota，由 createDailyQuota 包装为配额依赖）。
// 真正接线延期到 Task 16：平台注入数据库 client、配置模型 Secret、通过云端配额负控之后，
// 才注入 createDailyQuota(createQuotaStore(db))；在此之前 compare 按设计保持未配置。
// 仅供本地测试/开发使用的显式无限配额绝不允许出现在本文件。
Deno.serve(createHandler({ search: query => searchAll(query) }))
