# 复现实验与检查结果

[返回研究介绍](../README.md) · [中文稿](../paper/zh.pdf) · [汇总表](results/summary.csv) · [字段说明](FORMAT.txt)

以下命令均在 `analysis` 目录运行。参考环境为 Python 3.12.2。脚本使用断言核对结果，请保持 Python 的断言功能开启。

## 离线复算

```sh
python -m zipfile -e blocks.zip .
python test_bounds.py
python verify.py
python report.py
python audit.py --out replay
```

压缩包保存了两种候选策略下的边界集合和命中数。解压后会生成 `blocks/` 目录。无需联网或安装第三方包。

| 程序 | 核查内容 |
| --- | --- |
| [test_bounds.py](test_bounds.py) | 用穷举法核对 17,754 个二值案例和 800 个有符号增益案例的上下界及实现顺序 |
| [verify.py](verify.py) | 用独立的计数枚举方法验证 218,088 次查询比较，回放 590 份已保存的全局顺序 |
| [report.py](report.py) | 按数据集和分数精度输出论文中的统计量 |
| [audit.py](audit.py) | 调用 [bounds.py](bounds.py) 计算区间，构造并检验全局顺序，另存到 `replay/`，可与 `results/` 的三个同名文件比对 |

成功复核后，`verify.py` 最后一行应包含 `288 cells, 218088 query comparisons, 590 saved global orders`。

## 读懂一条结果

在 [summary.csv](results/summary.csv) 中筛选 `mode=all`、`dataset=arguana`、`bits=0`、`k=1`、`rival=b70`。基准为 BM25 参数 0.75，比较对象为 0.70。将两个精确分数字段 `pair_lo_fraction` 和 `pair_hi_fraction` 分别乘以 1,406，均得到 11。改为 `bits=6`，两个结果分别为 −2 和 19。

- `all` 保留零分候选，`positive` 在量化前排除原始零分文档。`bits=0` 表示未量化。`b50` 和 `tfidf` 分别代表 BM25 参数 0.50 与 TF–IDF 余弦相似度。
- `ind`、`cancel`、`pair` 分别代表独立排序、仅抵消完全相同的同分集合与容量、完整共享排序。差值和宽度按比例保存，乘以 100 得到百分点。
- `global_lo_seen` 和 `global_hi_seen` 是实际回放的最小与最大差值。`global_low_exact` 和 `global_high_exact` 标示相应端点是否已达理论界限。
- [queries.csv](results/queries.csv) 记录逐查询的命中数差，省略项的差值恒为零。[witnesses.jsonl](results/witnesses.jsonl) 保存可回放的顺序，未列出的文档按编号升序追加。查询和文档索引从零开始。

## 从原始语料重建

这一步需要联网下载数据，并会重写 `blocks/` 和 `results/`。若要保留离线核对结果，可在另一份仓库副本中运行。

```sh
python -m pip install -r requirements.txt
python score.py --download
python score.py --positive
python check_arguana.py
python audit.py
python verify.py
python report.py
python figures.py
```

[score.py](score.py) 从 [BEIR 官方数据发布页](https://github.com/beir-cellar/beir/wiki/Datasets-available) 对应的下载地址取得四个压缩包，核验 SHA-256 后读取。原始文档和查询全文未随仓库分发。下载和使用数据时请查阅各数据源的许可条件。

[check_arguana.py](check_arguana.py) 用于核对语料中缺失的 5 条正相关记录，以及原始分数下 14 组同分候选中有 10 组的标题与正文拼接后完全相同这一现象。不同计算环境下，浮点累加次序可能影响同分判定。

[figures.py](figures.py) 生成论文的两幅矢量图。另运行 `python readme_figure.py` 可重绘仓库首页的中文图，需要安装微软雅黑、苹方或 Noto Sans CJK SC 等中文字体。

## 论文源码

中文源码位于 [paper/zh-source](../paper/zh-source)。在该目录使用带有 ctex 和 Fandol 字体的 XeLaTeX 编译 `thesis.tex`，直至交叉引用和目录稳定。可选的 `unicode_map.py` 依赖 pypdf 和 pdfminer.six，能增强部分阅读器中的中文复制和搜索。英文 [LaTeX 源码包](../paper/arXiv-source.zip) 解压后用 pdfLaTeX 编译 `main.tex`。
