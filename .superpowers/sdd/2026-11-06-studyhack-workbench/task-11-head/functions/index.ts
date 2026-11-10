import { createHandler } from './handler.ts'
import { searchAll } from './providers/search.ts'

// 线上唯一入口：只做 search 组合。
// POST /compare 依赖服务端每日配额槽（Task 12 的数据库适配器）与模型 Secret，
// 在此之前它按设计保持未配置，因此这里不注入任何比较、模型或每日槽依赖；
// 仅供本地测试/开发使用的显式无限配额绝不允许出现在本文件。
Deno.serve(createHandler({ search: query => searchAll(query) }))
