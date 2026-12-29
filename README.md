# 知径 · 个性化学习路径推荐

给定学生的作答记录和目标知识点，系统估计掌握程度，结合先修关系与相似关系，推荐接下来 5 步或 10 步的练习。可以在网页上查看推荐顺序、探索知识图谱，并观察作答反馈如何影响后续安排。

[部署与排错](docs/deployment.md) · [数据下载](docs/data.md) · [实验复核](docs/experiments.md) · [演示视频](assets/demo.mp4)

![知径系统界面](assets/screenshots/overview.png)

## 在 Windows 上运行

安装 64 位 Python 3.12、3.9 和 Python Launcher，完整下载或克隆仓库。在项目根目录打开 PowerShell，依次执行以下命令，也可以按顺序双击这两个文件。

```powershell
.\setup.bat
.\start.bat
```

首次安装需要联网。启动后访问 <http://127.0.0.1:8731/>，演示结束运行 `stop.bat`。本地推荐使用已保存的图谱和模型，无需下载原始数据或填写 API 密钥。只有从头清洗数据时才需运行 `download.bat`。

## 实验与材料

| 目录 | 内容 |
| --- | --- |
| [analysis](analysis) | [探索性分析](analysis/eda.pdf)、[图表](analysis/figures)和[预测指标](analysis/tables/model_metrics.csv) |
| [data](data) · [scripts](scripts) · [verification](verification) | 数据来源、下载及清洗脚本、样本核查记录 |
| [reproduction](reproduction) · [third_party](third_party) | 知识追踪、DeepSeek 辅助构图、初版推荐策略和上游参考代码 |
| [stage6](stage6) | [原论文与本地初版对照](stage6/summary.csv)、评估轨迹和[评估报告](stage6/evaluation.pdf) |
| [improve](improve) | 扩图、重复动作惩罚及 [100 轮实验结果](improve/long_runs/paired100.csv) |
| [stage7](stage7) · [weights](weights) | 网页源码、构建产物、服务和模型分块 |
| [assets](assets) | [系统截图](assets/screenshots)与演示视频 |

## 怎样理解结果

本项目基于 [KnowLP](https://github.com/chanllon/KnowLP/tree/a9f0a2c) 做课程适配。两个数据集分别评估，样本范围和模型环境与原论文存在差异。网页默认使用初版策略，改进版结果单独保存在实验目录。

在 Junyi 的 10 步模拟中，初版平均增益为 0.1114，扩图训练后为 0.1582。ASSIST09 的 5 步实验中，加入重复惩罚后技能重复率由 54.67% 降至 52.80%。这些结果来自模拟环境，学生实际学习效果仍需课堂验证。

数据和第三方代码的使用须遵守各自来源的授权条件。仓库不包含原始 CSV、个人课程报告或密钥。
