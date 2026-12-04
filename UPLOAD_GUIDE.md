# 📦 GitHub 上传指南

## 当前项目结构

```
netease-music-archive/          (Git 仓库 - 要上传)
├── src/                        ✅ 源代码
│   ├── netease_api.py
│   ├── qrlogin.py
│   ├── storage.py
│   ├── netease_snapshot.py
│   └── diagnose.py
├── config.yaml                 ✅ 配置模板
├── .env.example               ✅ 环境变量模板
├── .gitignore                 ✅ Git 忽略规则
├── README.md                  ✅ 项目说明
├── QUICKSTART.md              ✅ 快速开始
├── LICENSE                    ✅ MIT 许可证
└── data/                      ❌ 不上传（已在 .gitignore）
    ├── .env                   (你的 Cookie)
    ├── songs/                 (792 首歌)
    ├── snapshots/             (快照)
    ├── meta/                  (缓存)
    └── recent_plays.jsonl     (播放记录)
```

## 上传步骤

### 1. 检查哪些文件会被提交

```bash
cd C:\Users\34096\AppData\Local\Claude-3p\local-agent-mode-sessions\0492d2a6\00000000\c8909e7a\outputs\netease-music-archive
git status
```

**应该看到：**
- ✅ src/ 下的所有 .py 文件
- ✅ README.md, LICENSE, config.yaml 等
- ❌ 看不到 data/ 目录
- ❌ 看不到 .env 文件

### 2. 初始化并提交

```bash
git init
git add .
git commit -m "Initial commit: 网易云音乐记忆索引"
```

### 3. 推送到 GitHub

在 GitHub 上你已经创建了空仓库 `netease-music-archive`，现在关联并推送：

```bash
git remote add origin https://github.com/sevendumark/netease-music-archive.git
git branch -M main
git push -u origin main
```

## ✅ 安全检查清单

- [x] `.env` 在 `.gitignore` 里（包含你的 Cookie）
- [x] `data/` 在 `.gitignore` 里（包含你的 792 首歌）
- [x] `config.yaml` 使用相对路径 `./data`
- [x] 所有源代码在 `src/` 目录
- [x] README 包含完整使用说明

## 📌 其他人克隆后的使用

```bash
git clone https://github.com/sevendumark/netease-music-archive.git
cd netease-music-archive

# 初始化（会创建 data/ 目录和 .env）
python src/netease_snapshot.py --init

# 开始快照
python src/netease_snapshot.py --snapshot
```

每个人的 `data/` 目录是独立的，不会互相影响。

## 🎉 完成！

上传后你可以：
1. 在其他电脑上 clone 下来使用
2. 随时回滚到这个工作版本
3. 分享给其他想备份网易云音乐的人
