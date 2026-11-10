import { createHandler } from './handler.ts'
import { searchAll } from './providers/search.ts'

Deno.serve(createHandler({ search: query => searchAll(query) }))
