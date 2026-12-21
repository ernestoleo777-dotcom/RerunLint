# Would the winner change? · 排行榜压力测试

[Interactive example](https://ernestoleo777-dotcom.github.io/RerunLint/stress.html) · [中文体验](https://ernestoleo777-dotcom.github.io/RerunLint/stress.html?lang=zh)

[![A single task changes the leader](../web/stress-preview.png)](https://ernestoleo777-dotcom.github.io/RerunLint/stress.html)

```sh
rak stress examples/stress/embedding.csv
rak stress examples/stress/embedding.csv --mode task
rak stress examples/stress/embedding.csv --omit PairClassification/LLMRTE3PC
```

The bundled CSV is a historical slice of [Embedder’s Dilemma scores, revision 12205e1](https://github.com/embeddings-benchmark/embedders-dilemma/blob/12205e1582f7522efc9e3e55487cba3fee83d36f/data/scores.csv). It uses 36 model labels, 37 tasks and scores scaled by 100. Three single omissions displace the unique leader under equal category weights. Switching to equal task weights changes 17 ranks. These results describe the supplied matrix only.

Use a complete CSV with `model` first, then 2–96 comparable task scores, 2–64 unique models, 1 MB maximum. Use `category/task` headers for groups. Higher wins unless you set `--lower`. Each group has equal weight by default, split equally among retained tasks. The web sliders set relative group weights.

For each challenger the solver sorts within-group leader margins and combines the best removals at each budget by dynamic programming. It retains one task per group and requires strict displacement. A tie at the top has no unique winner to displace. The weight threshold instead moves group probability mass to reach a tie with tasks fixed. Rank ranges summarize 400 paired resamples by default. They describe sensitivity to task selection, with no inference about training variance or independent real-world tasks.

上传完整的同尺度、同方向分数矩阵。默认类别等权，类别内任务等权。点击「应用反例」验证榜首是否变化，每类至少保留一项。权重边界给出打平所需的最小权重转移量。名次区间反映任务重采样的敏感性。历史快照不代表当前排名，名次变化也不能证明原论文有误。
