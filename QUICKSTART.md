# 快速开始指南

## 1. 准备环境

**系统要求**：
- Python 3.7+
- Windows 10+ / macOS / Linux

**依赖**（可选）：
```bash
# pyyaml 用于读取配置文件（如果没有会使用内置默认配置）
pip install pyyaml
```

## 2. 初始化

```bash
cd netease-music-archive
python netease_snapshot.py --init
```

选择登录方式：
- **扫码登录**（推荐）：自动保存完整 Cookie
- **手动粘贴**：从浏览器复制 Cookie（见下方）

### 手动获取 Cookie（备选方案）

1. 打开 https://music.163.com 并登录
2. 按 F12 打开开发者工具
3. 切换到 Network 标签
4. 刷新页面
5. 点击任意请求
6. 找到 Request Headers 中的 `Cookie` 字段
7. 复制完整内容（包含 MUSIC_U 和 __csrf）

## 3. 首次快照

```bash
python netease_snapshot.py --snapshot
```

这会：
- 获取你的喜欢列表
- 获取最近 300 条播放记录
- 获取今日推荐
- 获取私人雷达
- 获取配置的榜单（如抖音热歌榜）

**注意**：首次运行会比较慢，因为要下载所有歌曲的详情和歌词。

## 4. 查看结果

```
music-archive/
├── songs/              # 一歌一笔记
│   ├── 123456.md       # 歌曲 ID 为文件名
│   └── ...
├── snapshots/          # 按日期的快照
│   ├── daily/
│   ├── radar/
│   └── charts/
├── liked.json          # 喜欢列表
└── recent_plays.jsonl  # 播放记录
```

## 5. 设置定时任务（可选）

### Windows

```bash
python netease_snapshot.py --install-scheduler
```

或手动创建任务计划：
1. 打开"任务计划程序"
2. 创建基本任务
3. 触发器：每天，时间选择 06:00 和 22:00
4. 操作：启动程序
   - 程序：`python.exe` 的完整路径
   - 参数：`netease_snapshot.py --snapshot` 的完整路径
   - 起始于：项目目录

### macOS/Linux

添加到 crontab：

```bash
# 每天 06:00 和 22:00 执行
0 6,22 * * * cd /path/to/netease-music-archive && python3 netease_snapshot.py --snapshot
```

## 6. 查找歌曲

### 方法 1：直接问 AI

把 `music-archive/` 文件夹路径给 Claude 或 ChatGPT：

```
"帮我在这个文件夹里找一首歌，副歌有很多'啦啦啦'，女声，
好像是 2015 年前后的流行歌，最近两个月听过"
```

AI 会读取所有 `.md` 文件并做语义匹配。

### 方法 2：在 Obsidian 中使用

1. 打开 Obsidian，选择"打开文件夹作为仓库"
2. 选择 `music-archive/` 目录
3. 安装 Dataview 插件（可选）
4. 创建查询：

```dataview
TABLE title, artist, year, sources
FROM "songs"
WHERE contains(sources, "daily")
AND year >= 2015 AND year <= 2017
SORT year DESC
```

### 方法 3：全文搜索

在 `music-archive/songs/` 目录里用你喜欢的编辑器（VSCode、Sublime Text）搜索歌词关键词。

## 常见问题

### Q: Cookie 过期了怎么办？

重新运行 `python netease_snapshot.py --init` 扫码登录。

### Q: 获取歌词失败？

部分歌曲可能没有歌词或需要 VIP。可以在 `config.yaml` 中设置 `fetch_lyrics: false` 跳过。

### Q: 速度太慢？

调整 `config.yaml` 中的 `rate_limit.request_interval`（默认 0.4 秒），但太快可能触发风控。

### Q: 想要更多榜单？

在 `config.yaml` 的 `charts` 部分添加：

```yaml
charts:
  - name: douyin
    playlist_id: 7768317842  # 抖音热歌榜
  - name: bilibili
    playlist_id: 123456789   # 换成实际的歌单ID
  - name: netease_hot
    playlist_id: 3778678      # 网易云飙升榜
```

歌单 ID 可以从网易云歌单 URL 中获取：
`https://music.163.com/#/playlist?id=3778678`

## 高级功能

### Last.fm 曲风标签（可选）

1. 申请 API Key：https://www.last.fm/api/account/create
2. 添加到 `.env`：
   ```
   LASTFM_API_KEY=your_key_here
   ```
3. 在 `config.yaml` 启用：
   ```yaml
   genre_enhancement:
     enabled: true
   ```

下次运行时会自动查询并添加 `genre` 和 `region` 字段到笔记的 frontmatter。

### 私人雷达 ID 自定义

如果默认 ID (3136952023) 不对，可以在 `.env` 中覆盖：

```
NETEASE_PRIVATE_RADAR_ID=your_playlist_id
```

## 技术细节

- **加密**：使用纯 Python 实现的 AES-128-CBC + RSA（weapi 格式）
- **去重**：歌曲按 ID 去重，来源标记会合并
- **增量存储**：最近播放只追加新记录，快照按日期归档
- **容错**：单个歌曲失败不影响整体，会记录日志继续处理
