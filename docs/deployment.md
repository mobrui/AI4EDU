# Windows 本地部署

[返回首页](../README.md) · [数据下载](data.md) · [实验复核](experiments.md)

## 首次安装

完整解压项目，避免只下载网页目录。准备 Windows x64、Python 3.12 和 3.9。上游 AC 模块只提供 CPython 3.9 字节码，模型进程使用 3.9，网页服务和分析脚本使用 3.12。请保留仓库里的五份 `AC.cpython-39.pyc`，只加载可信来源的权重与字节码。

打开仓库根目录的 PowerShell，运行 `py -0p` 查看解释器，再运行 `.\setup.bat`。若需要分步排查，可手动执行同样的安装步骤。

```powershell
py -3.12 -m venv .venv-web
py -3.9 -m venv .venv-know
.\.venv-web\Scripts\python.exe -m pip install -r requirements.txt
.\.venv-know\Scripts\python.exe -m pip install -r requirements-model.txt
```

已有可用环境时，在同一终端把 `$env:ZHIJING_PY` 和 `$env:ZHIJING_MODEL_PY` 分别设为两个 python.exe 的绝对路径，即可跳过安装。

## 启动与核验

1. 双击 `start.bat`。脚本从 weights 恢复两个 Junyi 权重并校验 SHA-256，再启动 FastAPI 和两个独立模型进程。首次加载可能需要几十秒。
2. 在 <http://127.0.0.1:8731/> 选择数据集、学生、目标和 5 步或 10 步路径。切换数据集后重新生成，检查每一步的知识点和题目。历史回放使用归档的初始目标和种子。
3. 访问 <http://127.0.0.1:8731/api/status>，两个进程正常时返回 `{"app":"zhijing","ready":true}`。
4. 演示结束双击 `stop.bat`。关闭浏览器标签页后，服务仍会运行。

默认使用已构建的网页、初版策略和本地图谱。图谱页的扩展关系保存在 stage7/atlas.json，展示关系不会自动改变推理策略。在线解读需要在启动服务前设置环境变量 `DEEPSEEK_API_KEY`，未命中本地缓存时会向外部接口发送解读请求，可能计费。请勿输入可识别学生的信息。不要把密钥写入仓库。

## 常见问题

| 现象 | 检查方法 |
| --- | --- |
| 找不到 py 或指定版本 | 检查 Python Launcher 和两套解释器，或用解释器绝对路径创建环境 |
| 模型未就绪 | 查看 stage7/server.err 和 server.log，确认 3.9 环境、AC 字节码和权重完整 |
| 提示本地权重不同 | 先备份提示中的本地文件并移出原路径，再运行 start.bat |
| 访问到旧页面 | 先在原项目目录运行 stop.bat，确认 8731 端口空闲后重新启动 |
| GitHub Pages 无法推荐 | Pages 只托管静态文件。本项目依赖 Python 服务，仅监听本机，不要直接暴露到公网 |

## 修改前端

已有前端构建产物，日常演示无需 Node.js。修改源码后安装 Node.js 和 npm，再执行以下命令。

```powershell
Set-Location stage7
npm ci
npm run build
Set-Location ..
.\start.bat
```
