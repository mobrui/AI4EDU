# 数据下载与校验

[返回首页](../README.md) · [实验复核](experiments.md)

网页演示和已有结果复核可以跳过下载。从原始日志重新分析时，在根目录双击 `download.bat`，或使用下列任一命令。下载器只依赖 Python 3.12 标准库，优先使用已安装的 .venv-web。

| 需要的数据 | PowerShell 命令 | 原始作答记录 | 原始用户数 |
| --- | --- | ---: | ---: |
| [Junyi 2015](https://pslcdatashop.web.cmu.edu/Files?datasetId=1198) | `.\download.bat junyi` | 25,925,992 | 247,606 |
| [ASSIST09](https://sites.google.com/site/assistmentsdata/home/2009-2010-assistment-data/skill-builder-data-2009-2010) | `.\download.bat assist09` | 346,860 | 4,217 |
| 两套数据 | `.\download.bat` | | |

原始文件共约 2.73 GB，清洗和训练需要另留空间。下载目录为 `data/raw/junyi` 和 `data/raw/assist09`，Git 默认忽略。若要核验已有目录，运行 `.\download.bat all --output "D:\datasets\raw"`。分析脚本仍从默认目录读取。

## 如何确认下载正确

[来源清单](../data/sources.json) 记录了官方入口、固定版本镜像、文件大小和 SHA-256。Junyi 包含习题表、作答日志、关系标注和原始授权说明。ASSIST09 使用合并技能版 CSV，另生成来源记录。下载器对各文件分别校验，全部完成时显示 `All requested files verified.`。

网络中断后重新运行即可。支持范围请求的服务器可从 .part 继续下载，否则重新传输当前文件。若已有同名文件校验失败，请先移走并备份。不要用不同年份的 Junyi 数据替换，也不要为绕过校验而修改哈希。

Junyi 原始说明禁止商业使用。发表相关研究请引用 Chang、Hsu 和 Chen 的 *Modeling Exercise Relationships in E-Learning: A Unified Approach*（EDM 2015）。ASSIST09 的使用和引用请遵循上方数据提供方说明。
