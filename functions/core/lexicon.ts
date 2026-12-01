/** Deterministic CN→EN domain term mapping for query planning (zero-model).
 *  Longest-match first; unmapped CJK is reported, never silently dropped or invented. */
export type QueryPlan = {
  /** English route query; empty when the input carries no CJK. */
  english: string
  mapped: Array<[string, string]>
  unmapped: string[]
}

const LEXICON: Array<[string, string]> = [
  ['递归自我改进', 'recursive self-improvement'],
  ['大语言模型', 'large language model'],
  ['工具调用', 'tool calling'],
  ['工具使用', 'tool use'],
  ['强化学习', 'reinforcement learning'],
  ['思维链', 'chain-of-thought'],
  ['多智能体', 'multi-agent'],
  ['深度学习', 'deep learning'],
  ['机器学习', 'machine learning'],
  ['神经网络', 'neural network'],
  ['开放获取', 'open access'],
  ['同行评审', 'peer review'],
  ['影响因子', 'impact factor'],
  ['自我改进', 'self-improvement'],
  ['代码生成', 'code generation'],
  ['基准测试', 'benchmark'],
  ['第一性原理', 'first principles'],
  ['智能体', 'agent'],
  ['推理', 'reasoning'],
  ['检索', 'retrieval'],
  ['综述', 'survey'],
  ['评估', 'evaluation'],
  ['评测', 'evaluation'],
  ['基准', 'benchmark'],
  ['方法', 'method'],
  ['比较', 'comparison'],
  ['对比', 'comparison'],
  ['差异', 'difference'],
  ['预训练', 'pretraining'],
  ['微调', 'fine-tuning'],
  ['提示', 'prompting'],
  ['语义', 'semantic'],
  ['词法', 'lexical'],
  ['向量', 'embedding'],
  ['知识库', 'knowledge base'],
  ['论文', 'paper'],
  ['期刊', 'journal'],
  ['撤稿', 'retraction'],
  ['预印本', 'preprint'],
  ['摘要', 'abstract'],
  ['引用', 'citation'],
  ['被引', 'cited by'],
  ['分区', 'quartile'],
  ['预警', 'warning list'],
  ['自引率', 'self-citation rate'],
  ['审稿', 'peer review'],
  ['录用', 'acceptance'],
  ['规划', 'planning'],
  ['记忆', 'memory'],
  ['反思', 'reflection'],
  ['代理', 'agent'],
  ['自主', 'autonomous'],
  ['协作', 'collaboration'],
  ['博弈', 'game'],
  ['游戏', 'game'],
  ['检测', 'detection'],
  ['优化', 'optimization'],
  ['部署', 'deployment'],
  ['限流', 'rate limiting'],
  ['配额', 'quota'],
  ['归因', 'attribution'],
  ['可观测', 'observability'],
  ['门禁', 'gate'],
  ['负控', 'negative control'],
  ['预注册', 'preregistration'],
  ['幻觉', 'hallucination'],
  ['对齐', 'alignment'],
  ['安全', 'safety'],
  ['隐私', 'privacy'],
  ['联邦', 'federated'],
  ['扩散', 'diffusion'],
  ['注意力', 'attention'],
  ['变换器', 'transformer'],
  ['实验', 'experiment'],
  ['对照', 'controlled'],
  ['随机', 'randomized'],
  ['队列', 'cohort'],
  ['样本', 'sample'],
  ['效应量', 'effect size'],
  ['局限', 'limitation'],
  ['因果', 'causal'],
  ['验证', 'validation'],
  ['核查', 'verification'],
  ['可信', 'trustworthy'],
  ['可靠性', 'reliability'],
  ['排行榜', 'leaderboard'],
  ['数学', 'mathematical'],
  ['定理', 'theorem'],
  ['证明', 'proof'],
]

const CJK = /[一-龥]/
const SORTED = [...LEXICON].sort((a, b) => b[0].length - a[0].length)

export function translateQuery(query: string): QueryPlan {
  if (!CJK.test(query)) return { english: '', mapped: [], unmapped: [] }
  const covered = new Array<boolean>(query.length).fill(false)
  const mapped: Array<[string, string]> = []
  const englishTerms: string[] = []
  for (const [cn, en] of SORTED) {
    let at = query.indexOf(cn)
    let hit = false
    while (at >= 0) {
      let free = true
      for (let i = at; i < at + cn.length; i++) if (covered[i]) free = false
      if (free) {
        for (let i = at; i < at + cn.length; i++) covered[i] = true
        hit = true
      }
      at = query.indexOf(cn, at + 1)
    }
    if (hit) {
      mapped.push([cn, en])
      if (!englishTerms.includes(en)) englishTerms.push(en)
    }
  }
  const ascii = query.toLowerCase().match(/[a-z0-9]+/g) ?? []
  for (const word of ascii) if (word.length > 1 && !englishTerms.includes(word)) englishTerms.push(word)
  const unmapped: string[] = []
  let run = ''
  for (let i = 0; i <= query.length; i++) {
    const ch = i < query.length ? query[i] : ''
    if (CJK.test(ch) && !covered[i]) run += ch
    else {
      if (run.length >= 2) unmapped.push(run)
      run = ''
    }
  }
  return { english: englishTerms.join(' '), mapped, unmapped }
}