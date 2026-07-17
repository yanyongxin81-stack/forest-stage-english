# Forest Stage — 消失的森林舞台

一个手机端优先的高中英语词汇剧情学习 MVP。学生与四位原创角色推进生态主题剧情、点击词汇卡并完成练习；教师可以管理词汇、导入 CSV/XLSX、查看学习报告并配置合法语音。

## 技术与功能

- Vue 3 + Vite；FastAPI + SQLAlchemy + SQLite
- 19 个 Unit 1 生态词汇、16 个剧情节点、31 道练习
- 用户名密码登录、JWT 角色权限、学习记录与错词本
- 浏览器 Web Speech API、授权 mp3/wav 上传、可替换后端 TTS 接口

## 环境要求

- Python 3.10+
- Node.js 18+

## 安装并初始化

Windows PowerShell：

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m app.seed
```

macOS / Linux：

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m app.seed
```

初始化脚本可重复执行，不会重复创建内置数据。默认数据库是 `backend/forest_stage.db`。

## 启动后端

在已激活后端虚拟环境的终端中：

```powershell
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

接口文档：[http://localhost:8000/docs](http://localhost:8000/docs)

## 启动前端

另开终端：

```powershell
cd frontend
npm install
npm run dev -- --host 0.0.0.0
```

电脑访问 [http://localhost:5173](http://localhost:5173)。

测试账号：

| 身份 | 用户名 | 密码 |
|---|---|---|
| 学生 | `student` | `student123` |
| 教师 | `teacher` | `teacher123` |

开发环境可通过环境变量覆盖 `SECRET_KEY`、`DATABASE_URL`，前端可通过 `VITE_API_URL` 指定后端地址（不要包含末尾 `/api`）。生产使用前必须更换 `SECRET_KEY` 和测试密码。

## 局域网手机访问

1. 电脑和手机连接同一个 Wi-Fi。
2. Windows 运行 `ipconfig`，查找无线网卡 IPv4 地址，例如 `192.168.1.20`。
3. 保持上述前后端命令运行，并允许 Windows 防火墙访问 5173 和 8000 端口。
4. 创建 `frontend/.env.local`（或启动前设置环境变量）：

```text
VITE_API_URL=http://192.168.1.20:8000
```

5. 重启 Vite，在手机浏览器打开 `http://192.168.1.20:5173`。

若无法访问，确认网络不是“访客网络”、路由器没有开启客户端隔离，并用电脑浏览器先访问同一局域网 URL。

## 测试与构建

```powershell
cd backend
pytest -q

cd ..\frontend
npm test
npm run build
```

建议人工检查：学生登录 → 剧情 → 点击高亮词 → 播放单词/例句 → 三类练习 → 错词本 → 总结；教师登录 → 新增/编辑词汇 → 导入文件 → 报告 → 剧情语音配置与试听。

## 词汇导入

教师端接受 UTF-8 CSV 或 `.xlsx`。第一行必须含以下字段：

```text
word, phonetic, part_of_speech, meaning_zh, example, translation, unit, difficulty, tags
```

`word` 与 `meaning_zh` 必填；相同 `word + unit` 会更新已有词。仓库根目录提供 `sample_vocabulary.csv`。带练习记录的内置词会阻止删除，以保护学习数据。

## 语音与版权说明

本项目不包含、不抓取、不模仿《世界计划》的任何官方角色、立绘、Logo、声优原声、游戏音频或声音模型。角色与界面元素均为原创设计；项目也不提供声音克隆。

### 浏览器 TTS

默认 `WebSpeechVoiceProvider` 使用浏览器 Web Speech API。首次播放可能需要用户点击授权；不同系统可用音色不同，代码会优先选择匹配的英语系统声音，再用角色语速区分氛围。支持播放、暂停、继续、重复、语速调整和朗读位置高亮。如果浏览器不支持，会隐藏自动播放并显示提示；Chrome、Edge 和 Safari 的较新版本通常支持。

### 上传合法音频

教师在“语音”页可为节点上传不超过 10 MB 的 `.mp3`/`.wav`。文件保存在 `backend/uploads/`，数据库保存 URL。仅可上传自己制作、购买了对应授权或明确获准使用的音频。节点存在上传音频时优先播放该音频，否则使用浏览器 TTS。

### 替换为第三方 TTS

前端统一接口位于 `frontend/src/voice.js`：

```text
speak(text, language, voiceId, rate)
pause()
resume()
stop()
getAvailableVoices()
```

后端预留 `POST /api/tts/synthesize`。默认返回 HTTP 501，表示未配置云服务。接入 Azure Speech、Google Cloud TTS、Amazon Polly 或其他合法服务时，应在后端实现 provider：从环境变量读取密钥、将文本/语言/音色/语速映射到厂商 SDK、缓存生成文件到 `uploads/`，并返回可播放 URL；切勿把密钥写进前端。随后添加一个实现同一接口的前端 provider 即可切换。

## 数据备份

停止后端后，备份 `backend/forest_stage.db` 与 `backend/uploads/` 即可保留账号、剧情进度、答题记录、错词和授权音频。

## Render 免费版部署

仓库根目录包含 `Dockerfile` 和 `render.yaml`。在 Render 选择 **New → Blueprint**，连接 GitHub 仓库后选择该仓库即可部署；平台会自动生成 `SECRET_KEY`，构建 Vue 前端并由 FastAPI 从同一公网域名提供页面与 API。

免费版使用临时文件系统：服务休眠、重启或重新部署后，SQLite 学习数据和上传音频可能丢失，应用会自动恢复初始测试账号、词汇、剧情及练习。需要永久数据时，将服务升级为付费实例并把持久磁盘挂载到 `/app/data`。
