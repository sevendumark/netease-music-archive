#!/usr/bin/env python3
"""
网易云音乐记忆索引 - 主程序
定时快照喜欢、播放、推荐、雷达、榜单，存为 Markdown 笔记
"""
import argparse
import json
import logging
import os
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import List, Dict

from netease_api import NetEaseSession
from storage import MusicStorage
from qrlogin import run_cli_qr_login

# === 配置加载 ===
def load_env(env_path=None):
    """加载 .env 文件到环境变量"""
    if env_path is None:
        # 优先查找 ../data/.env，然后是 .env
        script_dir = Path(__file__).parent
        env_path = script_dir.parent / "data" / ".env"
        if not env_path.exists():
            env_path = script_dir.parent / ".env"
    else:
        env_path = Path(env_path)

    if not env_path.is_file():
        return
    with open(env_path, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            key, _, value = line.partition('=')
            key, value = key.strip(), value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
                value = value[1:-1]
            if key and key not in os.environ:
                os.environ[key] = value

def load_config():
    """加载 config.yaml"""
    try:
        import yaml
    except ImportError:
        # 如果没有 pyyaml，使用默认配置
        return {
            "output_dir": "./data",
            "snapshot_sources": ["liked", "recent_plays", "daily_recommend", "private_radar", "charts"],
            "charts": [{"name": "douyin", "playlist_id": 7768317842}],
            "timezone_offset": 8,
            "rate_limit": {"request_interval": 0.4, "batch_size": 50}
        }

    # 配置文件在上级目录
    config_path = Path(__file__).parent.parent / "config.yaml"
    if not config_path.exists():
        return {}
    with open(config_path, encoding='utf-8') as f:
        return yaml.safe_load(f) or {}

# === 全局配置 ===
load_env()
CONFIG = load_config()

NETEASE_COOKIE = os.environ.get("NETEASE_COOKIE", "")
NETEASE_CSRF = os.environ.get("NETEASE_CSRF", "")
NETEASE_UID = os.environ.get("NETEASE_UID", "")
LASTFM_API_KEY = os.environ.get("LASTFM_API_KEY", "")

OUTPUT_DIR = Path(CONFIG.get("output_dir", "./music-archive"))
TZ_OFFSET = CONFIG.get("timezone_offset", 8)
LOG_LEVEL = CONFIG.get("log_level", "INFO")

logging.basicConfig(
    level=getattr(logging, LOG_LEVEL),
    format='%(asctime)s [%(levelname)s] %(message)s'
)
logger = logging.getLogger(__name__)

# === 目录初始化 ===
def init_directories():
    """创建必要的目录结构"""
    dirs = [
        OUTPUT_DIR / "songs",
        OUTPUT_DIR / "snapshots" / "daily",
        OUTPUT_DIR / "snapshots" / "radar",
        OUTPUT_DIR / "snapshots" / "charts",
        OUTPUT_DIR / "meta",
    ]
    for d in dirs:
        d.mkdir(parents=True, exist_ok=True)
    logger.info(f"初始化输出目录: {OUTPUT_DIR.absolute()}")

# === 命令行接口 ===
def cmd_init():
    """初始化配置：扫码登录或手动输入 Cookie"""
    print("=== 网易云音乐记忆索引 - 初始化 ===\n")
    print("请选择登录方式：")
    print("1. 扫码登录（推荐）")
    print("2. 手动粘贴 Cookie")

    choice = input("\n请输入选项 [1/2]: ").strip()

    # .env 保存到 ../data/.env
    project_root = Path(__file__).parent.parent
    data_dir = project_root / "data"
    data_dir.mkdir(exist_ok=True)
    env_path = data_dir / ".env"

    if choice == "1":
        from qrlogin import run_cli_qr_login
        success = run_cli_qr_login(str(env_path))
        if not success:
            logger.error("扫码登录失败")
            return
    elif choice == "2":
        cookie = input("\n请粘贴完整 Cookie: ").strip()
        if not cookie:
            logger.error("Cookie 不能为空")
            return
        with open(env_path, "w", encoding="utf-8") as f:
            f.write(f"NETEASE_COOKIE={cookie}\n")
        logger.info(f"Cookie 已保存到 {env_path}")
    else:
        logger.error("无效的选项")
        return

    # 询问输出目录（默认 ./data）
    default_output = str(data_dir)
    output = input(f"\n输出目录 [默认: {default_output}]: ").strip() or default_output

    # 询问 Last.fm API Key（可选）
    lastfm_key = input("\nLast.fm API Key（可选，用于曲风标签，直接回车跳过）: ").strip()
    if lastfm_key:
        with open(env_path, "a", encoding="utf-8") as f:
            f.write(f"\nLASTFM_API_KEY={lastfm_key}\n")

    # 写入 config.yaml 到项目根目录
    config_path = project_root / "config.yaml"
    config = load_config()
    config["output_dir"] = output

    with open(config_path, "w", encoding="utf-8") as f:
        import yaml
        yaml.dump(config, f, allow_unicode=True, default_flow_style=False)

    print("\n✓ 初始化完成！")
    print(f"  输出目录: {output}")
    print("\n下一步：运行 python netease_snapshot.py --snapshot 进行首次快照")

def cmd_snapshot():
    """执行一次完整快照"""
    logger.info("开始快照...")
    init_directories()

    sources = CONFIG.get("snapshot_sources", [])

    if "liked" in sources:
        snapshot_liked()
    if "recent_plays" in sources:
        snapshot_recent_plays()
    if "daily_recommend" in sources:
        snapshot_daily_recommend()
    if "private_radar" in sources:
        snapshot_private_radar()
    if "charts" in sources:
        snapshot_charts()

    logger.info("快照完成")

def cmd_install_scheduler():
    """安装 Windows 任务计划"""
    print("=== 安装定时任务 ===\n")
    print("将创建两个任务：")
    print("  1. 每天 06:00 和 22:00 执行快照")
    print("  2. 开机后延迟 5 分钟执行一次")

    confirm = input("\n确认安装？[y/N]: ").strip().lower()
    if confirm != 'y':
        print("取消安装")
        return

    script_path = Path(__file__).absolute()
    python_exe = sys.executable

    # TODO: 实现 Windows 任务计划创建逻辑
    print("\n功能开发中，请手动创建任务计划：")
    print(f"  程序: {python_exe}")
    print(f"  参数: {script_path} --snapshot")
    print(f"  触发器: 每天 06:00 和 22:00")

# === 核心快照函数 ===
def snapshot_liked(cookie_file=None):
    """快照我喜欢的音乐"""
    logger.info("[快照] 我喜欢的音乐")

    session = get_session(cookie_file)
    storage = get_storage()

    # 获取所有喜欢的歌曲ID
    all_ids, error = session.get_liked_songs(offset=0, limit=100000)
    if error:
        logger.error(f"获取喜欢列表失败: {error}")
        return

    logger.info(f"找到 {len(all_ids)} 首喜欢的歌曲")

    # 保存ID列表
    storage.save_liked_list(all_ids)

    # 批量获取详情并保存笔记
    batch_size = CONFIG.get("rate_limit", {}).get("batch_size", 50)
    interval = CONFIG.get("rate_limit", {}).get("request_interval", 0.4)

    for i in range(0, len(all_ids), batch_size):
        batch = all_ids[i:i + batch_size]
        details, error = session.get_song_details(batch)

        if error:
            logger.warning(f"批次 {i}-{i+len(batch)} 获取详情失败: {error}")
            continue

        for song in details:
            # 获取歌词（可选）
            lyrics = None
            if CONFIG.get("song_details", {}).get("fetch_lyrics", True):
                lyrics, _ = session.get_song_lyrics(song['id'])
                time.sleep(interval * 0.5)  # 歌词请求间隔稍短

            # 保存笔记
            storage.save_song(song, lyrics, sources=['liked'], update_sources=True)

        logger.info(f"已处理 {min(i + batch_size, len(all_ids))}/{len(all_ids)}")
        time.sleep(interval)

def snapshot_recent_plays(cookie_file=None):
    """快照最近播放"""
    logger.info("[快照] 最近播放")

    session = get_session(cookie_file)
    storage = get_storage()

    records, error = session.get_recent_plays(limit=300)
    if error:
        logger.error(f"获取最近播放失败: {error}")
        return

    logger.info(f"找到 {len(records)} 条播放记录")

    # 追加到 JSONL
    storage.append_recent_plays(records)

    # 提取歌曲ID并保存笔记
    song_ids = [r['song_id'] for r in records]
    unique_ids = list(dict.fromkeys(song_ids))  # 去重保持顺序

    batch_size = CONFIG.get("rate_limit", {}).get("batch_size", 50)
    interval = CONFIG.get("rate_limit", {}).get("request_interval", 0.4)

    for i in range(0, len(unique_ids), batch_size):
        batch = unique_ids[i:i + batch_size]
        details, error = session.get_song_details(batch)

        if error:
            logger.warning(f"批次 {i}-{i+len(batch)} 获取详情失败: {error}")
            continue

        for song in details:
            lyrics = None
            if CONFIG.get("song_details", {}).get("fetch_lyrics", True):
                lyrics, _ = session.get_song_lyrics(song['id'])
                time.sleep(interval * 0.5)

            storage.save_song(song, lyrics, sources=['recent_plays'], update_sources=True)

        time.sleep(interval)

def snapshot_daily_recommend(cookie_file=None):
    """快照每日推荐"""
    logger.info("[快照] 每日推荐")

    session = get_session(cookie_file)
    storage = get_storage()
    today = datetime.now().strftime('%Y-%m-%d')

    song_ids, error = session.get_daily_recommend()
    if error:
        logger.error(f"获取每日推荐失败: {error}")
        return

    logger.info(f"今日推荐 {len(song_ids)} 首")

    # 保存快照
    storage.save_snapshot('daily', {
        'date': today,
        'count': len(song_ids),
        'song_ids': song_ids
    })

    # 保存歌曲笔记
    if song_ids:
        details, error = session.get_song_details(song_ids[:50])  # 限制50首
        if details:
            interval = CONFIG.get("rate_limit", {}).get("request_interval", 0.4)
            for song in details:
                lyrics = None
                if CONFIG.get("song_details", {}).get("fetch_lyrics", True):
                    lyrics, _ = session.get_song_lyrics(song['id'])
                    time.sleep(interval * 0.5)

                storage.save_song(song, lyrics, sources=[f'daily_{today}'], update_sources=True)
                time.sleep(interval)

def snapshot_private_radar(cookie_file=None):
    """快照私人雷达"""
    logger.info("[快照] 私人雷达")

    session = get_session(cookie_file)
    storage = get_storage()
    today = datetime.now().strftime('%Y-%m-%d')

    # 默认私人雷达歌单ID
    radar_id = int(os.environ.get("NETEASE_PRIVATE_RADAR_ID", "3136952023"))

    song_ids, error = session.get_playlist_songs(radar_id, limit=100)
    if error:
        logger.error(f"获取私人雷达失败: {error}")
        return

    logger.info(f"私人雷达 {len(song_ids)} 首")

    # 保存快照
    storage.save_snapshot('radar', {
        'date': today,
        'playlist_id': radar_id,
        'count': len(song_ids),
        'song_ids': song_ids
    })

    # 保存歌曲笔记
    if song_ids:
        details, error = session.get_song_details(song_ids[:50])
        if details:
            interval = CONFIG.get("rate_limit", {}).get("request_interval", 0.4)
            for song in details:
                lyrics = None
                if CONFIG.get("song_details", {}).get("fetch_lyrics", True):
                    lyrics, _ = session.get_song_lyrics(song['id'])
                    time.sleep(interval * 0.5)

                storage.save_song(song, lyrics, sources=[f'radar_{today}'], update_sources=True)
                time.sleep(interval)

def snapshot_charts(cookie_file=None):
    """快照榜单"""
    logger.info("[快照] 热门榜单")

    session = get_session(cookie_file)
    storage = get_storage()
    today = datetime.now().strftime('%Y-%m-%d')

    charts = CONFIG.get("charts", [])
    if not charts:
        logger.info("未配置榜单，跳过")
        return

    interval = CONFIG.get("rate_limit", {}).get("request_interval", 0.4)

    for chart in charts:
        name = chart.get('name', 'unknown')
        playlist_id = chart.get('playlist_id')

        if not playlist_id:
            logger.warning(f"榜单 {name} 缺少 playlist_id")
            continue

        logger.info(f"  榜单: {name} (ID: {playlist_id})")

        song_ids, error = session.get_playlist_songs(playlist_id, limit=100)
        if error:
            logger.error(f"  获取榜单 {name} 失败: {error}")
            continue

        logger.info(f"  找到 {len(song_ids)} 首")

        # 保存快照
        storage.save_snapshot(f'chart_{name}', {
            'date': today,
            'chart_name': name,
            'playlist_id': playlist_id,
            'count': len(song_ids),
            'song_ids': song_ids
        })

        # 保存歌曲笔记（只保存前30首）
        if song_ids:
            details, error = session.get_song_details(song_ids[:30])
            if details:
                for song in details:
                    lyrics = None
                    if CONFIG.get("song_details", {}).get("fetch_lyrics", True):
                        lyrics, _ = session.get_song_lyrics(song['id'])
                        time.sleep(interval * 0.5)

                    storage.save_song(song, lyrics, sources=[f'chart_{name}_{today}'], update_sources=True)
                    time.sleep(interval)

# === 全局单例 ===
_SESSION = None
_STORAGE = None

def get_session(cookie_file=None) -> NetEaseSession:
    """获取网易云会话（单例）"""
    global _SESSION
    if _SESSION is None:
        # 优先使用 cookie_file
        if cookie_file:
            from pathlib import Path
            _SESSION = NetEaseSession.from_cookie_file(str(Path(cookie_file).absolute()))
        elif NETEASE_COOKIE:
            _SESSION = NetEaseSession(NETEASE_COOKIE, NETEASE_CSRF)
        else:
            raise RuntimeError("未配置 NETEASE_COOKIE，请先运行 init")
        _SESSION = NetEaseSession(NETEASE_COOKIE, NETEASE_CSRF)
    return _SESSION

def get_storage() -> MusicStorage:
    """获取存储管理器（单例）"""
    global _STORAGE
    if _STORAGE is None:
        _STORAGE = MusicStorage(OUTPUT_DIR)
    return _STORAGE

# === 主入口 ===
def main():
    parser = argparse.ArgumentParser(description="网易云音乐记忆索引")
    parser.add_argument("--init", action="store_true", help="初始化配置（扫码登录）")
    parser.add_argument("--snapshot", action="store_true", help="执行一次完整快照")
    parser.add_argument("--install-scheduler", action="store_true", help="安装定时任务")

    args = parser.parse_args()

    if args.init:
        cmd_init()
    elif args.snapshot:
        cmd_snapshot()
    elif args.install_scheduler:
        cmd_install_scheduler()
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
