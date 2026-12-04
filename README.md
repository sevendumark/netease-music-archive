# 网易云音乐记忆索引

**一个轻量的 Python 工具，定时快照你的网易云音乐听歌记录，存成 Markdown 笔记，方便用拟声词和模糊线索找回"耳熟但想不起名字"的歌。**

## 核心功能

- 📦 **定时快照**：自动保存喜欢列表、播放记录、每日推荐、私人雷达、热门榜单
- 📝 **Markdown 存储**：一歌一笔记，frontmatter + 歌词正文，Obsidian 友好
- 🔍 **模糊查找**：把整个文件夹给 AI，用"副歌有啦啦啦、女声、2015年左右"这种线索找歌
- 🔒 **零依赖**：纯 Python 标准库实现（可选 pyyaml），包含完整 AES + RSA 加密
- 💾 **增量存储**：播放记录只追加新的，快照按日期归档，不重复拉取

## 使用场景

> "今天刷视频听到一首很熟的歌，但只记得副歌有很多拟声词，视频 BGM 和口播混在一起也识别不出来。我最后是一首首翻我最近加入网易云'我喜欢的音乐'才找到的。"

这个工具把你可能听过的歌圈定在一个小集合里（喜欢列表 + 最近播放 + 每日推荐 + 雷达 + 榜单），然后用模糊线索在这个集合里搜，比在全网海量曲库里搜靠谱得多。

## 快速开始

### 1. 克隆项目

```bash
git clone https://github.com/your-username/netease-music-archive.git
cd netease-music-archive
```

### 2. 初始化（配置 Cookie）

```bash
python src/netease_snapshot.py --init
```

选择登录方式：
- **扫码登录**（推荐，但可能因网易云风控失败）
- **手动粘贴 Cookie**（见下方）

#### 手动获取 Cookie（推荐）

1. 打开 https://music.163.com 并登录
2. 按 F12 打开开发者工具
3. 切换到 **Network** 标签
4. 刷新页面（Ctrl+R）
5. 点击任意请求
6. 在 **Request Headers** 中找到 `Cookie:` 这一整行
7. 复制完整内容（应包含 `MUSIC_U=...; __csrf=...; os=pc; ...`）

**注意**：必须复制完整的 Cookie 字符串（多个 `key=value` 用分号分隔），不要只复制 `MUSIC_U` 的值。

### 3. 首次快照

```bash
python src/netease_snapshot.py --snapshot
```

这会获取：
- 你的喜欢列表（全量）
- 最近 300 条播放记录
- 今日推荐
- 私人雷达
- 配置的榜单（默认抖音热歌榜）

**首次运行较慢**（需要下载所有歌曲详情和歌词），后续运行会快很多。

### 4. 查看结果

```
data/
├── songs/              # 一歌一笔记
│   ├── 123456.md
│   └── ...
├── snapshots/          # 按日期的快照
│   ├── daily/
│   ├── radar/
│   └── charts/
├── liked.json          # 喜欢列表
└── recent_plays.jsonl  # 播放记录
```

每首歌是一个 Markdown 文件，格式：

```markdown
---
netease_id: 123456
title: 歌名
artist: [歌手A, 歌手B]
album: 专辑名
year: 2020
sources: [liked, daily_2026-12-04]
first_seen: 2026-12-04
---

# 歌名

**艺术家**: 歌手A / 歌手B
**专辑**: 专辑名
**时长**: 3:45
**发行年份**: 2020

**网易云链接**: [打开](https://music.163.com/#/song?id=123456)

## 歌词
...
```

## 定时运行

### Windows 任务计划程序

```bash
python netease_snapshot.py --install-scheduler
```

或手动创建任务：
1. 打开"任务计划程序"
2. 创建基本任务
3. 触发器：每天 06:00 和 22:00
4. 操作：
   - 程序：`python.exe` 的完整路径
   - 参数：`src/netease_snapshot.py --snapshot` 的完整路径
   - 起始于：项目目录

### macOS/Linux (crontab)

```bash
# 每天 06:00 和 22:00 执行
0 6,22 * * * cd /path/to/netease-music-archive && python3 src/netease_snapshot.py --snapshot
```

## 查找歌曲

### 方法 1：直接问 AI（推荐）

把 `data/` 文件夹路径给 Claude 或 ChatGPT：

```
"帮我在这个文件夹里找一首歌，副歌有很多'啦啦啦'，
女声，好像是 2015 年前后的流行歌，最近两个月听过"
```

AI 会读取所有 `.md` 文件并做语义匹配。

### 方法 2：在 Obsidian 中使用

1. 打开 Obsidian，选择"打开文件夹作为仓库"
2. 选择 `data/` 目录
3. 安装 Dataview 插件（可选）
4. 创建查询：

```dataview
TABLE title, artist, year, sources
FROM "songs"
WHERE year >= 2015 AND year <= 2017
SORT year DESC
```

### 方法 3：全文搜索

在 VSCode、Sublime Text 等编辑器中打开 `music-archive/songs/` 目录，搜索歌词关键词。

## 配置说明

编辑 `config.yaml` 自定义行为：

```yaml
# 输出目录
output_dir: ./music-archive

# 要快照的来源
snapshot_sources:
  - liked
  - recent_plays
  - daily_recommend
  - private_radar
  - charts

# 榜单配置（可添加多个）
charts:
  - name: douyin
    playlist_id: 7768317842  # 抖音热歌榜
  - name: netease_hot
    playlist_id: 3778678     # 网易云飙升榜

# 歌曲详情选项
song_details:
  fetch_lyrics: true         # 是否获取歌词
  fetch_translation: true    # 是否获取翻译

# 请求频率限制（防止触发风控）
rate_limit:
  request_interval: 0.4      # 请求间隔（秒）
  batch_size: 50            # 每批处理数量
```

## 常见问题

### Q: Cookie 过期了怎么办？

重新运行 `python netease_snapshot.py --init` 粘贴新 Cookie。

### Q: 扫码登录一直失败？

网易云可能检测到自动化请求。建议使用手动粘贴 Cookie 的方式（见上方）。

### Q: 获取歌词失败？

部分歌曲可能没有歌词或需要 VIP。可以在 `config.yaml` 中设置 `fetch_lyrics: false` 跳过。

### Q: 速度太慢？

调整 `config.yaml` 中的 `rate_limit.request_interval`（默认 0.4 秒），但太快可能触发风控。

### Q: 想要更多榜单？

在 `config.yaml` 的 `charts` 部分添加：

```yaml
charts:
  - name: bilibili
    playlist_id: 123456789   # 换成实际的歌单ID
```

歌单 ID 从网易云 URL 获取：`https://music.163.com/#/playlist?id=3778678`

## 技术细节

- **加密**：纯 Python 实现 AES-128-CBC + RSA（weapi 格式），无需 `pycryptodome`
- **去重**：歌曲按 ID 去重，来源标记会合并
- **增量存储**：最近播放只追加新记录，快照按日期归档
- **容错**：单个歌曲失败不影响整体，会记录日志继续处理

## 依赖

- Python 3.7+
- **可选**：`pyyaml`（用于读取配置文件，如果没有会使用内置默认配置）

```bash
pip install pyyaml
```

## 许可证

MIT License

## 致谢

- 核心加密实现参考自 [hiSlowMo/netease-music-studio](https://github.com/hiSlowMo/netease-music-studio)
- Markdown 笔记格式参考自 [miaoche2-cell/obsidian-netease-sync](https://github.com/miaoche2-cell/obsidian-netease-sync)

## 贡献

欢迎提 Issue 和 PR！

---

**免责声明**：本项目仅供个人学习和使用，请勿用于商业用途。使用本工具产生的任何后果由使用者自行承担。
