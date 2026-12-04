# 快速上手指南

## 🎯 5 分钟开始使用

### 第一步：安装依赖

```bash
python -m pip install -r requirements.txt
```

### 第二步：登录

```bash
python src/main.py init
```

**选择手机验证码登录**：
1. 输入你的手机号（如 13800138000）
2. 查看手机短信，输入收到的验证码
3. 看到 "✅ 登录成功" 即可

### 第三步：创建存档

```bash
python src/main.py snapshot
```

等待程序完成，所有数据会保存在 `data/snapshots/` 目录。

## 📁 查看结果

打开 `data/snapshots/` 文件夹，你会看到：

```
data/snapshots/
├── liked_20261204.md           # 我喜欢的音乐
├── recent_plays_20261204.md    # 最近播放
├── daily_recommend_20261204.md # 每日推荐
├── private_radar_20261204.md   # 私人漫游
└── charts_20261204.md          # 排行榜
```

用任何文本编辑器或 Markdown 查看器打开即可！

## 🔄 定期备份

建议每周或每月运行一次：

```bash
python src/main.py snapshot
```

每次运行会生成新的带日期的文件，不会覆盖旧的。

## ⚠️ 注意事项

1. **首次运行会比较慢**：需要获取所有歌曲的详情
2. **保护 Cookie 文件**：`data/cookie.json` 包含登录凭证，不要分享
3. **定期登录**：Cookie 过期后需要重新运行 `init` 命令

## 🆘 遇到问题？

### 登录失败

```bash
# 重新登录
python src/main.py init
```

### 验证码没收到

- 检查手机号是否正确
- 等待 1 分钟后重试

### 程序卡住不动

- 正常现象，处理大量歌曲需要时间
- 可以看日志输出了解进度

## 🎉 完成！

现在你的网易云音乐收藏已经备份到本地了。

随时可以用 Obsidian、VS Code 或其他 Markdown 工具查看和搜索！
