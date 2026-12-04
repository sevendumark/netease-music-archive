#!/usr/bin/env python3
"""
网易云音乐 API 封装
基于 hiSlowMo/netease-music-studio (MIT)
"""
import base64
import hashlib
import json
import logging
import secrets
import ssl
import string
import time
import urllib.request
import urllib.parse
import urllib.error
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

# === 常量 ===
_UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
       '(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36')

# weapi 加密常量
_WEAPI_PRESET_KEY = b'0CoJUm6Qyw8W8jud'
_WEAPI_IV = b'0102030405060708'
_WEAPI_PUB_E = 0x010001
_WEAPI_MODULUS = int(
    '00e0b509f6259df8642dbc35662901477df22677ec152b5ff68ace615bb7'
    'b725152b3ab17a876aea8a5aa76d2e417629ec4ee341f56135fccf695280'
    '104e0312ecbda92557c93870114af6c9d05c4f7f0c3685b7a46bee255932'
    '575cce10b424d813cfe4875d3e82047b97ddef52741d546b8e289dc6935b'
    '3ece0462db0a22b8e7', 16
)

# === Cookie 管理 ===
class NetEaseSession:
    def __init__(self, cookie: str = None, csrf: str = ""):
        self.cookie = cookie or ""
        self.csrf = csrf
        self._uid = None
        self._device_cookies = self._generate_device_cookies()

    @classmethod
    def from_cookie_file(cls, cookie_file: str):
        """从 cookie.json 文件加载"""
        import json
        from pathlib import Path

        cookie_path = Path(cookie_file)
        if not cookie_path.exists():
            raise FileNotFoundError(f"Cookie 文件不存在: {cookie_file}")

        with open(cookie_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        music_u = data.get('MUSIC_U', '')
        if not music_u:
            raise ValueError("Cookie 文件中没有 MUSIC_U")

        return cls(cookie=f"MUSIC_U={music_u}")

    def _generate_device_cookies(self) -> Dict[str, str]:
        """生成设备标识 Cookie"""
        nuid = secrets.token_hex(16)
        now_ms = int(time.time() * 1000)
        tag = ''.join(secrets.choice(string.ascii_lowercase) for _ in range(6))
        return {
            '__remember_me': 'true',
            'ntes_kaola_ad': '1',
            '_ntes_nuid': nuid,
            '_ntes_nnid': f'{nuid},{now_ms}',
            'WNMCID': f'{tag}.{now_ms}.01.0',
            'WEVNSM': '1.0.0',
            'NMTID': '00O' + secrets.token_hex(19),
            'os': 'pc',
            'appver': '3.1.17.204416',
            'osver': 'Microsoft-Windows-10-Professional-build-19045-64bit',
            'channel': 'netease',
        }

    def _parse_cookie(self, raw: str) -> Dict[str, str]:
        """解析 Cookie 字符串"""
        raw = (raw or '').strip()
        if raw and '=' not in raw:
            raw = 'MUSIC_U=' + raw
        jar = {}
        for part in raw.split(';'):
            key, sep, value = part.strip().partition('=')
            if sep and key:
                jar[key] = value.strip()
        return jar

    def build_cookie_header(self) -> str:
        """构建完整 Cookie 头"""
        jar = self._parse_cookie(self.cookie)
        if self.csrf and '__csrf' not in jar:
            jar['__csrf'] = self.csrf
        for key, value in self._device_cookies.items():
            jar.setdefault(key, value)
        return '; '.join(f'{k}={v}' for k, v in jar.items())

    def get_csrf(self) -> str:
        """获取 CSRF token"""
        return self._parse_cookie(self.cookie).get('__csrf') or self.csrf or ''

    def get_uid(self) -> Optional[str]:
        """获取用户 UID（缓存）"""
        if self._uid:
            return self._uid

        # 尝试多个接口
        attempts = [
            # 接口1：用户账号信息
            ('/api/nuser/account/get', 'GET', None),
            # 接口2：weapi 格式
            ('/weapi/w/nuser/account/get', 'POST', {}),
        ]

        for path, method, payload in attempts:
            try:
                if method == 'GET':
                    result = self._netease_request(path, method='GET')
                else:
                    result = self._weapi_request(path, payload or {})

                if result.get('code') == 200:
                    # 尝试从多个可能的字段提取 UID
                    account = result.get('account') or {}
                    profile = result.get('profile') or {}

                    uid = (account.get('id') or
                          profile.get('userId') or
                          profile.get('id'))

                    if uid and str(uid).isdigit():
                        self._uid = str(uid)
                        logger.debug(f"获取到用户 UID: {self._uid}")
                        return self._uid
            except Exception as e:
                logger.debug(f"尝试接口 {path} 失败: {e}")
                continue

        logger.error("所有获取 UID 的接口都失败了")
        return None

    # === SSL Context ===
    _ssl_context = None

    @classmethod
    def _get_ssl_context(cls):
        """创建 SSL 上下文（单例）"""
        if cls._ssl_context is None:
            cls._ssl_context = ssl.create_default_context()
        return cls._ssl_context

    # === HTTP 请求 ===
    def _netease_request(self, path: str, data=None, method='POST') -> Dict:
        """明文 API 请求"""
        url = f'https://music.163.com{path}'
        headers = {
            'Cookie': self.build_cookie_header(),
            'Content-Type': 'application/x-www-form-urlencoded',
            'User-Agent': _UA,
            'Referer': 'https://music.163.com/',
        }
        try:
            body = urllib.parse.urlencode(data).encode() if data else None
            req = urllib.request.Request(url, data=body, headers=headers, method=method)
            opener = urllib.request.build_opener(
                urllib.request.HTTPSHandler(context=self._get_ssl_context())
            )
            with opener.open(req, timeout=15) as resp:
                return json.loads(resp.read())
        except urllib.error.HTTPError as e:
            try:
                body = json.loads(e.read().decode('utf-8'))
                return body if isinstance(body, dict) else {"code": e.code, "error": str(e)}
            except:
                return {"code": e.code, "error": f"HTTP {e.code}"}
        except Exception as e:
            logger.error(f"请求失败 [{path}]: {e}")
            return {"code": -1, "error": str(e)}

    # === AES-128-CBC 加密（纯 Python 实现）===
    @staticmethod
    def _rotl8(x, s):
        return ((x << s) | (x >> (8 - s))) & 0xFF

    @staticmethod
    def _xtime(a):
        return ((a << 1) ^ 0x1B) & 0xFF if a & 0x80 else a << 1

    @classmethod
    def _build_sbox(cls):
        """构建 AES S-box"""
        sbox = [0] * 256
        p = q = 1
        while True:
            p = p ^ ((p << 1) & 0xFF) ^ (0x1B if p & 0x80 else 0)
            q ^= q << 1
            q ^= q << 2
            q ^= q << 4
            q &= 0xFF
            if q & 0x80:
                q ^= 0x09
            x = q ^ cls._rotl8(q, 1) ^ cls._rotl8(q, 2) ^ cls._rotl8(q, 3) ^ cls._rotl8(q, 4)
            sbox[p] = x ^ 0x63
            if p == 1:
                break
        sbox[0] = 0x63
        return sbox

    _SBOX = None

    @classmethod
    def _get_sbox(cls):
        if cls._SBOX is None:
            cls._SBOX = cls._build_sbox()
        return cls._SBOX

    @classmethod
    def _expand_key(cls, key):
        """AES 密钥扩展"""
        sbox = cls._get_sbox()
        w = [list(key[i:i + 4]) for i in range(0, 16, 4)]
        rcon = 1
        for i in range(4, 44):
            t = list(w[i - 1])
            if i % 4 == 0:
                t = t[1:] + t[:1]
                t = [sbox[b] for b in t]
                t[0] ^= rcon
                rcon = cls._xtime(rcon)
            w.append([w[i - 4][j] ^ t[j] for j in range(4)])
        return [sum(w[r * 4:r * 4 + 4], []) for r in range(11)]

    @classmethod
    def _encrypt_block(cls, block, rks):
        """AES 加密单个块"""
        sbox = cls._get_sbox()
        s = [b ^ k for b, k in zip(block, rks[0])]
        for r in range(1, 11):
            s = [sbox[b] for b in s]
            s = [s[((i // 4 + i % 4) % 4) * 4 + i % 4] for i in range(16)]
            if r != 10:
                m = []
                for c in range(4):
                    a = s[c * 4:c * 4 + 4]
                    t = a[0] ^ a[1] ^ a[2] ^ a[3]
                    m += [a[i] ^ t ^ cls._xtime(a[i] ^ a[(i + 1) % 4]) for i in range(4)]
                s = m
            s = [b ^ k for b, k in zip(s, rks[r])]
        return s

    @classmethod
    def _aes_cbc_encrypt(cls, data: bytes, key: bytes, iv: bytes) -> bytes:
        """AES-128-CBC 加密"""
        pad = 16 - len(data) % 16
        data = data + bytes([pad]) * pad
        rks = cls._expand_key(key)
        prev = list(iv)
        out = bytearray()
        for i in range(0, len(data), 16):
            prev = cls._encrypt_block([b ^ p for b, p in zip(data[i:i + 16], prev)], rks)
            out += bytes(prev)
        return bytes(out)

    def _weapi_encrypt(self, payload: Dict) -> Dict[str, str]:
        """weapi 加密"""
        text = json.dumps(payload).encode()
        alphabet = string.ascii_letters + string.digits
        secret = ''.join(secrets.choice(alphabet) for _ in range(16)).encode()
        first = base64.b64encode(self._aes_cbc_encrypt(text, _WEAPI_PRESET_KEY, _WEAPI_IV))
        params = base64.b64encode(self._aes_cbc_encrypt(first, secret, _WEAPI_IV)).decode()
        rs = pow(int(secret[::-1].hex(), 16), _WEAPI_PUB_E, _WEAPI_MODULUS)
        return {'params': params, 'encSecKey': format(rs, 'x').zfill(256)}

    def _weapi_request(self, path: str, payload: Optional[Dict] = None) -> Dict:
        """weapi 加密请求"""
        csrf = self.get_csrf()
        payload = dict(payload or {}, csrf_token=csrf)
        url = f'https://music.163.com/weapi{path}?csrf_token={urllib.parse.quote(csrf, safe="")}'
        headers = {
            'Cookie': self.build_cookie_header(),
            'Content-Type': 'application/x-www-form-urlencoded',
            'User-Agent': _UA,
            'Referer': 'https://music.163.com/',
            'Origin': 'https://music.163.com',
        }
        try:
            body = urllib.parse.urlencode(self._weapi_encrypt(payload)).encode()
            req = urllib.request.Request(url, data=body, headers=headers, method='POST')
            opener = urllib.request.build_opener(
                urllib.request.HTTPSHandler(context=self._get_ssl_context())
            )
            with opener.open(req, timeout=15) as resp:
                return json.loads(resp.read())
        except urllib.error.HTTPError as e:
            try:
                body = json.loads(e.read().decode('utf-8'))
                return body if isinstance(body, dict) else {"code": e.code, "error": str(e)}
            except:
                return {"code": e.code, "error": f"HTTP {e.code}"}
        except Exception as e:
            logger.error(f"weapi 请求失败 [{path}]: {e}")
            return {"code": -1, "error": str(e)}

    # === 高级 API ===
    def get_liked_songs(self, offset: int = 0, limit: int = 100) -> Tuple[Optional[List[int]], Optional[str]]:
        """获取喜欢的歌曲ID列表"""
        uid = self.get_uid()
        if not uid:
            return None, "无法获取用户 UID"

        result = self._netease_request(
            f'/api/song/like/get?{urllib.parse.urlencode({"uid": uid})}',
            method='GET'
        )

        if result.get('code') != 200:
            return None, f"获取失败: {result.get('error', result.get('code'))}"

        ids = result.get('ids', [])
        if not isinstance(ids, list):
            return None, "返回数据格式错误"

        # 过滤并返回分页结果
        valid_ids = [int(i) for i in ids if isinstance(i, (int, str)) and str(i).isdigit()]
        return valid_ids[offset:offset + limit], None

    def get_recent_plays(self, limit: int = 100) -> Tuple[Optional[List[Dict]], Optional[str]]:
        """获取最近播放记录（带时间戳）"""
        result = self._weapi_request('/play-record/song/list', {'limit': limit})

        if result.get('code') != 200:
            # 尝试旧接口
            result = self._netease_request(
                f'/api/play-record/song/list?limit={limit}',
                method='GET'
            )

        if result.get('code') != 200:
            return None, f"获取失败: {result.get('error', result.get('code'))}"

        data = result.get('data', {})
        raw_records = data.get('list', [])

        if not isinstance(raw_records, list):
            return None, "返回数据格式错误"

        records = []
        for record in raw_records:
            if not isinstance(record, dict):
                continue
            song = record.get('data', record)
            song_id = song.get('id')
            if not (isinstance(song_id, (int, str)) and str(song_id).isdigit()):
                continue

            # 提取时间戳（多种可能的字段名）
            timestamp = (record.get('playTime') or record.get('time') or
                        record.get('timestamp') or 0)

            records.append({
                'song_id': int(song_id),
                'song_name': song.get('name', ''),
                'artists': song.get('ar', []),
                'album': (song.get('al') or {}).get('name', ''),
                'timestamp': timestamp,
            })

        return records[:limit], None

    def get_daily_recommend(self) -> Tuple[Optional[List[int]], Optional[str]]:
        """获取每日推荐歌曲ID"""
        result = self._netease_request('/api/v3/discovery/recommend/songs', method='GET')

        if result.get('code') != 200:
            return None, f"获取失败: {result.get('error', result.get('code'))}"

        data = result.get('data', {})
        songs = data.get('dailySongs', result.get('recommend', []))

        if not isinstance(songs, list):
            return None, "返回数据格式错误"

        song_ids = [
            int(s['id']) for s in songs
            if isinstance(s, dict) and isinstance(s.get('id'), (int, str)) and str(s.get('id')).isdigit()
        ]

        return song_ids, None

    def get_playlist_songs(self, playlist_id: int, limit: int = 1000) -> Tuple[Optional[List[int]], Optional[str]]:
        """获取歌单歌曲ID列表（用于私人雷达和榜单）"""
        result = self._weapi_request('/v3/playlist/detail', {'id': playlist_id, 'n': limit})

        if result.get('code') != 200:
            # 尝试旧接口
            result = self._netease_request(
                f'/api/playlist/detail?id={playlist_id}',
                method='GET'
            )

        if result.get('code') != 200:
            return None, f"获取歌单失败: {result.get('error', result.get('code'))}"

        playlist = result.get('playlist', {})
        track_ids = playlist.get('trackIds', [])

        if isinstance(track_ids, list):
            ids = [
                int(t['id']) if isinstance(t, dict) else int(t)
                for t in track_ids[:limit]
                if (isinstance(t, dict) and t.get('id')) or isinstance(t, (int, str))
            ]
            return ids, None

        return None, "歌单数据格式错误"

    def get_song_details(self, song_ids: List[int]) -> Tuple[Optional[List[Dict]], Optional[str]]:
        """批量获取歌曲详情"""
        if not song_ids:
            return [], None

        ids_str = ','.join(str(i) for i in song_ids[:50])  # 限制50个
        result = self._netease_request(f'/api/song/detail?ids=[{ids_str}]', method='GET')

        if result.get('code') != 200:
            return None, f"获取详情失败: {result.get('error', result.get('code'))}"

        songs = result.get('songs', [])
        if not isinstance(songs, list):
            return None, "返回数据格式错误"

        details = []
        for s in songs:
            if not isinstance(s, dict):
                continue

            artists = s.get('ar', [])
            artist_names = [a.get('name', '') for a in artists if isinstance(a, dict)]

            album = s.get('al', {})
            if not isinstance(album, dict):
                album = {}

            details.append({
                'id': s.get('id'),
                'name': s.get('name', ''),
                'artists': artist_names,
                'album': album.get('name', ''),
                'album_id': album.get('id'),
                'cover_url': album.get('picUrl', ''),
                'duration': s.get('dt', 0) // 1000,  # 毫秒转秒
                'year': s.get('publishTime', 0) // 31536000000 + 1970 if s.get('publishTime') else None,
            })

        return details, None

    def get_song_lyrics(self, song_id: int) -> Tuple[Optional[Dict], Optional[str]]:
        """获取歌词"""
        result = self._netease_request(f'/api/song/lyric?id={song_id}&lv=1&tv=1', method='GET')

        if result.get('code') != 200:
            return None, f"获取歌词失败: {result.get('error', result.get('code'))}"

        lrc_block = result.get('lrc', {})
        tlyric_block = result.get('tlyric', {})

        if not isinstance(lrc_block, dict):
            lrc_block = {}
        if not isinstance(tlyric_block, dict):
            tlyric_block = {}

        return {
            'lrc': lrc_block.get('lyric', ''),
            'translation': tlyric_block.get('lyric', ''),
        }, None
