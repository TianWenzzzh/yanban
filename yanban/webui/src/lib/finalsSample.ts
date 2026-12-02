export const sampleTitle = "多智能体怎样协作？";
export const sampleQuestion = "比较多智能体框架如何组织协作，并判断摘要能否支持直接比较效果。";
export const sampleLicense = "https://creativecommons.org/licenses/by/4.0/";

// 「核对」是一个主张而不是装饰：只有逐条回到 arXiv 摘要页比过题名、引句原文、许可，才允许把这个日期往后推。
// 2026-12-02 一次核对：两条 abs 页的 citation_title 与正文引句逐字命中，license 链接均为 licenses/by/4.0/。
export const sampleCheckedOn = "2026-12-02";

export const samplePapers = [
  {
    id: "2308.08155v2",
    name: "AutoGen",
    title: "AutoGen: Enabling Next-Gen LLM Applications via Multi-Agent Conversation",
    authors: "Qingyun Wu, Gagan Bansal, Jieyu Zhang, Yiran Wu, Beibin Li, Erkang Zhu, Li Jiang, Xiaoyun Zhang, Shaokun Zhang, Jiale Liu, Ahmed Hassan Awadallah, Ryen W White, Doug Burger, Chi Wang",
    url: "https://arxiv.org/abs/2308.08155v2",
    finding: "通过能彼此对话的智能体共同完成任务。",
    quote: "AutoGen is an open-source framework that allows developers to build LLM applications via multiple agents that can converse with each other to accomplish tasks.",
  },
  {
    id: "2303.17760v2",
    name: "CAMEL",
    title: 'CAMEL: Communicative Agents for "Mind" Exploration of Large Language Model Society',
    authors: "Guohao Li, Hasan Abed Al Kader Hammoud, Hani Itani, Dmitrii Khizbullin, Bernard Ghanem",
    url: "https://arxiv.org/abs/2303.17760v2",
    finding: "通过角色扮演组织智能体的自主协作。",
    quote: "To address the challenges of achieving autonomous cooperation, we propose a novel communicative agent framework named role-playing.",
  },
];

export const sampleLimit = "这两段摘要未提供同一测试条件下的可比指标。";

export function sampleMarkdown(): string {
  return [
    `# ${sampleTitle}`,
    `离线示例 · ${sampleCheckedOn} 核对 · 公开论文摘要节选`,
    sampleQuestion,
    ...samplePapers.map(paper =>
      `## ${paper.title}\n\n${paper.authors}（2023）\n\n协作方式：${paper.finding}\n\n` +
      `> ${paper.quote}\n\n[arXiv:${paper.id}](${paper.url}) · [CC BY 4.0](${sampleLicense})`,
    ),
    `## 同条件效果对比\n\n未知。${sampleLimit}`,
  ].join("\n\n") + "\n";
}
