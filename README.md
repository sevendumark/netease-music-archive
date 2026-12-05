# 网易云音乐存档工具 v2.0.0

![网易云音乐存档工具界面截图](./截图.png)

Windows 10/11 x64 用户可在 [v2.0.0 下载页](https://github.com/sevendumark/netease-music-archive/releases/tag/v2.0.0) 选择安装版 MSI 或免安装 ZIP。桌面版支持手机验证码登录、五类快照、运行日志、结果预览，以及白天蓝和黑夜紫两种主题。使用步骤见 [安装指南](INSTALL_GUI.md)。

📦 自动备份网易云音乐收藏、播放历史、推荐和榜单，生成 Markdown 格式的本地存档。

## ✨ 特性

- 🎵 **全面备份**：喜欢的音乐、播放历史、每日推荐、私人漫游、排行榜
- 📝 **Markdown 格式**：方便查看、搜索和版本管理
- 🔐 **手机验证码登录**：简单快捷，无需扫码
- 💾 **本地存储**：所有数据保存在本地，完全掌控

## 🚀 快速开始

### 1. 克隆仓库

```bash
git clone https://github.com/sevendumark/netease-music-archive.git
cd netease-music-archive
```

### 2. 安装依赖

```bash
python -m pip install -r requirements.txt
```

### 3. 初始化（登录）

```bash
python src/main.py init
```

选择**手机验证码登录**：
1. 输入手机号
2. 收到验证码后输入
3. 登录成功，Cookie 自动保存到 `data/cookie.json`

### 4. 创建存档

```bash
python src/main.py snapshot
```

等待几分钟，程序会自动获取你的音乐数据并生成 Markdown 文件。

## 📂 目录结构

```
netease-music-archive/
├── src/
│   ├── main.py              # 主程序入口
│   ├── phone_login.py       # 手机验证码登录
│   ├── netease_api.py       # 网易云 API 封装
│   ├── netease_snapshot.py  # 快照生成逻辑
│   ├── storage.py           # 本地存储管理
│   └── crypto.py            # 加密工具
├── data/
│   ├── cookie.json          # 登录凭证（不上传）
│   ├── snapshots/           # 快照存档
│   └── songs/               # 歌曲详情缓存
├── .env.example             # 配置文件模板
├── .gitignore
└── README.md
```

## 🛠️ 命令说明

### 初始化（登录）

```bash
python src/main.py init
```

手机验证码登录，生成 Cookie 文件。

### 创建快照

```bash
python src/main.py snapshot
```

创建以下快照：
- **我喜欢的音乐** (`liked_YYYYMMDD.md`)
- **最近播放** (`recent_plays_YYYYMMDD.md`)
- **每日推荐** (`daily_recommend_YYYYMMDD.md`)
- **私人漫游** (`private_radar_YYYYMMDD.md`)
- **排行榜** (`charts_YYYYMMDD.md`)

所有文件保存在 `data/snapshots/` 目录。

## 📄 生成的文件格式

### 我喜欢的音乐

```markdown
# 我喜欢的音乐 (2026-12-04)

找到 792 首喜欢的歌曲

## 歌曲列表

### 1. 歌曲名 - 艺术家
- 歌曲ID: 123456
- 专辑: 专辑名
- 时长: 04:32
- 链接: https://music.163.com/#/song?id=123456
```

## ⚙️ 配置说明

登录后会自动生成 `data/cookie.json`，无需手动配置。

如果需要使用传统的 `.env` 配置（不推荐），请复制 `.env.example` 并填写：

```bash
cp .env.example .env
# 编辑 .env，填写 NETEASE_COOKIE
```

## 🔒 隐私说明

- 所有数据仅保存在本地 `data/` 目录
- Cookie 文件包含登录凭证，请勿分享
- `.gitignore` 已配置，不会上传个人数据到 Git

## 🐛 常见问题

### 验证码登录失败？

1. 检查手机号是否正确（格式：13800138000）
2. 确认验证码在有效期内（60秒）
3. 网络连接是否正常

### Cookie 过期？

重新运行 `python src/main.py init` 登录即可。

### 数据太多，处理很慢？

正常现象。每首歌需要调用 API 获取详情，速率限制约每秒 3 首。

## 📜 开源许可

MIT License

## 🙏 致谢

- 基于 [Binaryify/NeteaseCloudMusicApi](https://github.com/Binaryify/NeteaseCloudMusicApi) 的 API 研究
- 加密实现参考 [hiSlowMo/netease-music-studio](https://github.com/hiSlowMo/netease-music-studio)

## 📮 联系方式

有问题或建议？欢迎提 Issue！

---

**v2.0 更新**（2026-12-04）
- ✅ 新增手机验证码登录
- ✅ 移除不稳定的二维码登录
- ✅ 优化 Cookie 管理
- ✅ 改进用户体验
