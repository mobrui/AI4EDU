# 复核与重跑实验

[返回首页](../README.md) · [部署](deployment.md) · [下载数据](data.md)

以下 PowerShell 命令均从项目根目录运行。复核会重写部分指标表，重训会生成新的模型文件，建议使用工作副本。

## 一、核对归档结果

只需 Python 3.12 和 requirements.txt 中的依赖，无需 GPU、API 密钥或原始数据。

```powershell
.\.venv-web\Scripts\python.exe -X utf8 verify.py
```

最终显示 PASS 表示验证集标签、Accuracy、AUC、混淆矩阵、两种路径长度、三个随机种子及选轮结果通过复核。未生成清洗表时使用已保存的频率预测。

- [预测指标](../analysis/tables/model_metrics.csv) 比较技能频率基线与 DKT。答对为正类，TN 对应正确识别的错答，FP 对应漏掉的错答。关注学习预警时应同时查看错答召回率。
- [推荐初版](../stage6/summary.csv) 对照论文与本地结果。[分阶段比较](../improve/long_runs/paired100.csv) 给出平均模拟增益与重复率。两项指标分别衡量模拟掌握度变化和练习重复情况。
- [训练曲线](../improve/progress100.html) 记录 100 轮变化。05 为扩图，06 加入重复惩罚。共用 5 步训练策略，用 5 步和 10 步验证得分均值选轮。

## 二、从 CSV 重做分析

```powershell
.\download.bat
$python = ".\.venv-web\Scripts\python.exe"
& $python -X utf8 scripts/stage.py
& $python -X utf8 scripts/clean.py
& $python -X utf8 analysis/mine.py
& $python -X utf8 analysis/verify.py
& $python -X utf8 analysis/metrics.py
```

先检查哈希，将 ASSIST09 的 Windows-1252 文本转为 UTF-8，然后生成 data/processed。作答按事件计数，多技能题只在技能层拆分。查看 verification 中的排除原因和分区表，再对照 analysis/tables 中的统计结果。

[图表成品](../analysis/figures) 已保留。若需重绘，请安装 Chrome、Node.js 和 npm，在 analysis 目录依次执行 `npm ci`、`node build.cjs`、`node print.cjs` 和 `node model_charts.cjs`，之后返回根目录。

## 三、可选训练

预测训练另需在 3.12 环境安装与显卡匹配的 PyTorch，原实验使用 2.5.1+cu121。清洗后依次执行以下命令。最后两条用于拟合推荐阶段使用的模型。

```powershell
$python = ".\.venv-web\Scripts\python.exe"
& $python -X utf8 reproduction/kt/train_kt.py
& $python reproduction/kt/coverage.py
& $python reproduction/kt/audit_metrics.py
& $python -X utf8 reproduction/kt/train_kt.py --full
& $python reproduction/kt/coverage.py --full
```

构图代码和预计算结果在 reproduction/graphs。原构图使用独立 GraphRAG 0.2.2 环境及 DeepSeek，以下实验直接复用图文件。归档保留关键权重和评估记录，未保留每轮权重。

长训练需使用支持 CUDA 的 3.9 模型环境。在新的工作副本保留 improve/runs 中的初始权重和十轮对照表，将已有 improve/long_runs 移到副本外备份后再运行。每组按 05、06 顺序训练，已有完成标记会跳过该阶段。

```powershell
.\.venv-web\Scripts\python.exe scripts/restore.py
powershell.exe -NoProfile -ExecutionPolicy Bypass -File improve/hundred.ps1 -Dataset assist09
powershell.exe -NoProfile -ExecutionPolicy Bypass -File improve/hundred.ps1 -Dataset junyi
```

重新训练占用较多磁盘和显存。硬件、依赖版本和随机性可能造成数值差异。
