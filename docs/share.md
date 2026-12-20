# RerunLint demo kit · 演示素材

[Open the case](https://ernestoleo777-dotcom.github.io/RerunLint/#pullm) · [16.5 s MP4](https://ernestoleo777-dotcom.github.io/RerunLint/pullm-demo.mp4) · [Screenshot](../web/pullm-preview.png) · [Sources and limits](validation.md)

## English post

Why does a paper report 0.017 when I get 0.018 from the same ten runs?

In this PULLM example the paper matches the authors’ summary. Recomputing
sample SD from the rounded seed scores gives 0.0175325. The last digit
changes. We’d need more precision to explain why.

[Switch between the two sources](https://ernestoleo777-dotcom.github.io/RerunLint/#pullm)
or try a LaTeX table and CSV of your own. RerunLint runs in your browser.
If it misses a layout, [send a tiny example with invented numbers](https://github.com/ernestoleo777-dotcom/RerunLint/issues/new?template=table-layout.yml).

## 中文发布稿

同一组实验，为什么论文里写的是 0.017，我重算却得到 0.018？

拿 PULLM 的一个表格单元格试试。作者公布的汇总值和论文一致，但用十次已舍入的实验记录重算，样本标准差是 0.0175325。要判断差异来自哪里，还需要更高精度的原始记录。

[打开 RerunLint，切换两种数据来源](https://ernestoleo777-dotcom.github.io/RerunLint/?lang=zh#pullm)。也可以直接打开自己的 LaTeX 表格和 CSV，在浏览器中核对。遇到无法解析的格式，欢迎[用虚构数字提交最小示例](https://github.com/ernestoleo777-dotcom/RerunLint/issues/new?template=table-layout.yml)。

## Demo narration

| Time | On screen | What to say |
| --- | --- | --- |
| 0–5 s | Ten seed values and one mismatch | The paper shows 0.017. The saved scores give a sample SD that rounds to 0.018. |
| 5–8 s | Published summary | Switch sources and the cell matches. Check precision before changing a manuscript. |
| 8–14 s | Seed 9 is edited | This is a hypothetical edit. Only the browser copy changes. |
| 14–16.5 s | Reset | Follow each seed link back to its published CSV row. |

The recording uses the [PULLM supplement](https://github.com/kapacc/pullm/blob/ed2955844ab744742c1c73bafa6f39c263a76263/paper/supplement.tex#L35)
and [saved scores](https://github.com/kapacc/pullm/blob/ed2955844ab744742c1c73bafa6f39c263a76263/outputs/benchmark_runs.csv).
The short TeX example is adapted. Describe the discrepancy as a review prompt.
The 1,163 controlled edits in the validation report measure detection on selected
cells, not accuracy across papers.

## Interactive rounding demo

[Open the lab](https://ernestoleo777-dotcom.github.io/RerunLint/#precision).
Start with the paper's 0.017 and expand the compatible scores. Switch to the
altered 0.019 control. The intervals separate. Link the [assumptions](precision.md)
when sharing and distinguish the constructed example from original data.

[中文演示](https://ernestoleo777-dotcom.github.io/RerunLint/?lang=zh#precision)。
先展开一组可以复算的成绩，再切到修改过标准差的对照组。只有第一组来自论文，
示例中的高精度成绩由程序构造。

## Trace a source · 溯源演示

[Open CRC-GAD](https://ernestoleo777-dotcom.github.io/RerunLint/#evidence/crc/seeds/f98c792b00900443).
Search for `main_results.csv#L17`. Which seven table entries use this record?
Open the last entry to see the maximum absolute gap across four levels.

[中文演示](https://ernestoleo777-dotcom.github.io/RerunLint/?lang=zh#evidence/crc/seeds/f98c792b00900443)。
搜 `main_results.csv#L17`，可以反查到依赖这行记录的七格。点下一页查看跨四个水平的最大绝对偏差。
