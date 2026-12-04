#!/usr/bin/env python3
"""
存储逻辑：生成 Markdown 笔记和快照
"""
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)

# === Markdown 笔记生成 ===
def generate_song_markdown(song: Dict, lyrics: Optional[Dict] = None, sources: List[str] = None) -> str:
    """生成歌曲 Markdown 笔记

    Args:
        song: 歌曲详情 {id, name, artists, album, duration, year, cover_url, ...}
        lyrics: 歌词 {lrc, translation}
        sources: 来源标记 ['liked', 'daily_2026-12-04', ...]
    """
    sources = sources or []

    # Frontmatter
    frontmatter_lines = [
        "---",
        f"netease_id: {song['id']}",
        f"title: {_escape_yaml(song.get('name', ''))}",
        f"artist: [{', '.join(_escape_yaml(a) for a in song.get('artists', []))}]",
        f"album: {_escape_yaml(song.get('album', ''))}",
    ]

    if song.get('year'):
        frontmatter_lines.append(f"year: {song['year']}")

    if song.get('duration'):
        frontmatter_lines.append(f"duration: {song['duration']}")

    # 来源标记
    if sources:
        frontmatter_lines.append(f"sources: [{', '.join(sources)}]")

    # 首次记录时间
    frontmatter_lines.append(f"first_seen: {datetime.now().strftime('%Y-%m-%d')}")

    frontmatter_lines.append("---")

    # 正文
    body_lines = [
        "",
        f"# {song.get('name', '未知歌曲')}",
        "",
    ]

    # 基本信息
    artists_str = " / ".join(song.get('artists', []))
    body_lines.extend([
        f"**艺术家**: {artists_str}",
        f"**专辑**: {song.get('album', '未知')}",
    ])

    if song.get('duration'):
        minutes = song['duration'] // 60
        seconds = song['duration'] % 60
        body_lines.append(f"**时长**: {minutes}:{seconds:02d}")

    if song.get('year'):
        body_lines.append(f"**发行年份**: {song['year']}")

    body_lines.append("")
    body_lines.append(f"**网易云链接**: [打开](https://music.163.com/#/song?id={song['id']})")
    body_lines.append("")

    # 歌词
    if lyrics and lyrics.get('lrc'):
        body_lines.append("## 歌词")
        body_lines.append("")
        body_lines.append("```lrc")
        body_lines.append(lyrics['lrc'].strip())
        body_lines.append("```")
        body_lines.append("")

        if lyrics.get('translation'):
            body_lines.append("## 翻译")
            body_lines.append("")
            body_lines.append("```lrc")
            body_lines.append(lyrics['translation'].strip())
            body_lines.append("```")
            body_lines.append("")

    return "\n".join(frontmatter_lines + body_lines)

def _escape_yaml(value: str) -> str:
    """转义 YAML 特殊字符"""
    if not value:
        return ""
    value = str(value)
    # 如果包含特殊字符，加引号
    if any(c in value for c in [':', '#', '[', ']', '{', '}', ',', '&', '*', '!', '|', '>', "'", '"', '%', '@', '`']):
        # 转义双引号
        value = value.replace('"', '\\"')
        return f'"{value}"'
    return value

# === 文件管理 ===
class MusicStorage:
    def __init__(self, output_dir: Path):
        self.output_dir = output_dir
        self.songs_dir = output_dir / "songs"
        self.snapshots_dir = output_dir / "snapshots"
        self.meta_dir = output_dir / "meta"

        # 确保目录存在
        for d in [self.songs_dir, self.snapshots_dir / "daily",
                  self.snapshots_dir / "radar", self.snapshots_dir / "charts", self.meta_dir]:
            d.mkdir(parents=True, exist_ok=True)

    def save_song(self, song: Dict, lyrics: Optional[Dict] = None,
                  sources: List[str] = None, update_sources: bool = True) -> Path:
        """保存或更新歌曲笔记

        Args:
            song: 歌曲详情
            lyrics: 歌词
            sources: 新的来源标记
            update_sources: 是否追加来源到已有笔记

        Returns:
            保存的文件路径
        """
        song_id = song['id']
        file_path = self.songs_dir / f"{song_id}.md"

        # 如果文件已存在且需要追加来源
        if file_path.exists() and update_sources and sources:
            existing_sources = self._extract_sources(file_path)
            sources = list(set(existing_sources + sources))  # 去重

        content = generate_song_markdown(song, lyrics, sources)

        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)

        logger.debug(f"保存歌曲: {song.get('name')} ({song_id})")
        return file_path

    def _extract_sources(self, file_path: Path) -> List[str]:
        """从已有笔记中提取 sources"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            # 简单解析 frontmatter
            if content.startswith('---'):
                parts = content.split('---', 2)
                if len(parts) >= 2:
                    frontmatter = parts[1]
                    for line in frontmatter.split('\n'):
                        if line.strip().startswith('sources:'):
                            # sources: [a, b, c]
                            sources_str = line.split(':', 1)[1].strip()
                            if sources_str.startswith('[') and sources_str.endswith(']'):
                                sources_str = sources_str[1:-1]
                                return [s.strip() for s in sources_str.split(',') if s.strip()]
        except Exception as e:
            logger.warning(f"解析已有笔记 sources 失败: {e}")

        return []

    def save_snapshot(self, snapshot_type: str, data: Dict, date: Optional[str] = None):
        """保存快照到 JSON

        Args:
            snapshot_type: 'daily', 'radar', 'chart_{name}'
            data: 快照数据
            date: 日期字符串（YYYY-MM-DD），默认今天
        """
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')

        # 确定子目录
        if snapshot_type == 'daily':
            subdir = self.snapshots_dir / "daily"
        elif snapshot_type == 'radar':
            subdir = self.snapshots_dir / "radar"
        elif snapshot_type.startswith('chart_'):
            subdir = self.snapshots_dir / "charts"
        else:
            subdir = self.snapshots_dir

        file_path = subdir / f"{snapshot_type}_{date}.json"

        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        logger.info(f"保存快照: {file_path.name}")
        return file_path

    def save_liked_list(self, song_ids: List[int]):
        """保存喜欢列表（全量）"""
        file_path = self.output_dir / "liked.json"

        data = {
            "updated_at": datetime.now().isoformat(),
            "count": len(song_ids),
            "song_ids": song_ids
        }

        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        logger.info(f"保存喜欢列表: {len(song_ids)} 首")
        return file_path

    def append_recent_plays(self, records: List[Dict]):
        """追加最近播放记录（JSONL 格式，增量）"""
        file_path = self.output_dir / "recent_plays.jsonl"

        # 读取已有记录，去重
        existing_records = set()
        if file_path.exists():
            with open(file_path, 'r', encoding='utf-8') as f:
                for line in f:
                    try:
                        record = json.loads(line)
                        # 用 (song_id, timestamp) 作为去重键
                        key = (record.get('song_id'), record.get('timestamp'))
                        existing_records.add(key)
                    except:
                        continue

        # 追加新记录
        new_count = 0
        with open(file_path, 'a', encoding='utf-8') as f:
            for record in records:
                key = (record.get('song_id'), record.get('timestamp'))
                if key not in existing_records:
                    f.write(json.dumps(record, ensure_ascii=False) + '\n')
                    existing_records.add(key)
                    new_count += 1

        logger.info(f"追加最近播放: {new_count} 条新记录")
        return file_path

    def load_genre_cache(self) -> Dict:
        """加载曲风缓存"""
        cache_path = self.meta_dir / "genre_cache.json"
        if not cache_path.exists():
            return {}

        try:
            with open(cache_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return {}

    def save_genre_cache(self, cache: Dict):
        """保存曲风缓存"""
        cache_path = self.meta_dir / "genre_cache.json"

        with open(cache_path, 'w', encoding='utf-8') as f:
            json.dump(cache, f, ensure_ascii=False, indent=2)

        logger.debug("曲风缓存已更新")
