# 项目结构说明

## 📁 完整目录树

```
netease-music-archive/
├── src/                          # 源代码目录（上传到 Git）
│   ├── netease_api.py           # 网易云 API 封装（weapi 加密）
│   ├── qrlogin.py               # 扫码登录模块
│   ├── storage.py               # Markdown 笔记生成
│   ├── netease_snapshot.py      # 主程序入口
│   └── diagnose.py              # Cookie 诊断工具
│
├── data/                         # 数据目录（不上传，在 .gitignore）
│   ├── .env                     # 你的 Cookie（MUSIC_U=...）
│   ├── songs/                   # 歌曲笔记（一歌一 .md）
│   │   ├── 123456.md
│   │   └── ...（792 首）
│   ├── snapshots/               # 按日期的快照
│   │   ├── daily/              # 每日推荐
│   │   ├── radar/              # 私人雷达
│   │   └── charts/             # 热门榜单
│   ├── meta/                    # 曲风标签缓存
│   └── recent_plays.jsonl       # 播放记录（JSONL 格式）
│
├── config.yaml                   # 配置文件（上传）
├── .env.example                 # 环境变量模板（上传）
├── .gitignore                   # Git 忽略规则（上传）
├── README.md                    # 项目说明（上传）
├── QUICKSTART.md                # 快速开始指南（上传）
├── LICENSE                      # MIT 许可证（上传）
├── UPLOAD_GUIDE.md              # GitHub 上传指南（上传）
└── PROJECT_STRUCTURE.md         # 本文件（上传）
```

## 🔄 文件流向

### 初始化流程
```
1. 用户运行: python src/netease_snapshot.py --init
2. 程序检查 config.yaml 是否存在
   ├─ 不存在 → 在项目根目录创建 config.yaml
   └─ 存在 → 读取配置
3. 获取 Cookie
   ├─ 方式 1: 扫码登录（调用 qrlogin.py）
   └─ 方式 2: 手动粘贴完整 Cookie
4. 保存 .env 到 data/.env
5. 创建 data/ 子目录结构
```

### 快照流程
```
1. 用户运行: python src/netease_snapshot.py --snapshot
2. 加载 data/.env 中的 Cookie
3. 调用 netease_api.py 获取数据
4. 通过 storage.py 生成 Markdown 笔记
5. 保存到 data/ 目录：
   ├─ data/songs/*.md         （喜欢的歌曲）
   ├─ data/snapshots/daily/   （每日推荐）
   ├─ data/snapshots/radar/   （私人雷达）
   ├─ data/snapshots/charts/  （热门榜单）
   └─ data/recent_plays.jsonl （播放记录）
```

## 🔒 安全设计

### 什么会上传到 GitHub
- ✅ `src/` 下的所有源代码
- ✅ 配置模板（`config.yaml`，默认 `output_dir: ./data`）
- ✅ 环境变量模板（`.env.example`，不含真实 Cookie）
- ✅ 文档（README、LICENSE、QUICKSTART 等）

### 什么不会上传（已在 .gitignore）
- ❌ `data/` 整个目录（包含你的 792 首歌曲数据）
- ❌ `.env` 文件（包含你的 MUSIC_U Cookie）
- ❌ `__pycache__/`、`*.log` 等临时文件

### Cookie 存储位置
```
data/.env          ← 真实 Cookie（不上传）
.env.example       ← 模板（上传，供其他人参考格式）
```

## 🚀 使用场景

### 场景 1：个人使用
```bash
# 克隆或下载项目
cd netease-music-archive

# 初始化（创建 data/ 和 .env）
python src/netease_snapshot.py --init

# 定时快照（每天 2 次）
python src/netease_snapshot.py --snapshot
```

### 场景 2：多台电脑同步
```bash
# 电脑 A
cd netease-music-archive
python src/netease_snapshot.py --snapshot
# data/ 目录通过云盘同步到电脑 B

# 电脑 B
cd netease-music-archive
# 直接使用同步过来的 data/
python src/netease_snapshot.py --snapshot
```

### 场景 3：分享给朋友
```
1. 朋友 clone GitHub 仓库
2. 运行 --init 创建自己的 data/ 和 .env
3. 开始使用（他的数据和你的完全独立）
```

## 📝 路径解析优先级

### config.yaml 查找顺序
```
1. 项目根目录: netease-music-archive/config.yaml
2. 当前工作目录: ./config.yaml
3. 用户主目录: ~/.netease-music-archive/config.yaml
```

### .env 查找顺序
```
1. data/.env（config.yaml 中的 output_dir 下）
2. 项目根目录: .env（向上兼容）
3. 当前工作目录: ./.env
```

## 🎯 设计理念

1. **源码与数据分离**：`src/` 是通用代码，`data/` 是个人数据
2. **开箱即用**：clone 后运行 `--init` 即可使用
3. **隐私优先**：敏感数据（Cookie、歌曲列表）不上传
4. **易于备份**：整个 `data/` 目录可以直接打包备份
5. **多用户友好**：每个人创建自己的 `data/` 目录，互不干扰

## 🔧 维护建议

### 定期备份
```bash
# 备份整个 data/ 目录
tar -czf music-archive-backup-$(date +%Y%m%d).tar.gz data/

# 或者使用云盘同步
# 把 data/ 目录放到 Dropbox / OneDrive / iCloud
```

### 更新代码
```bash
# 拉取最新代码（不会影响你的 data/）
git pull origin main

# 你的 data/ 目录完全不受影响
python src/netease_snapshot.py --snapshot
```

---

**项目重组完成！** 🎉

现在可以安全地推送到 GitHub 了。
