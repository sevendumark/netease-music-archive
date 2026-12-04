#!/usr/bin/env python3
"""
网易云音乐扫码登录
基于 hiSlowMo/netease-music-studio 的 qrlogin.py (MIT)
使用 weapi 加密格式
"""
import base64
import hashlib
import json
import logging
import secrets
import string
import time
import urllib.request
import urllib.parse
from typing import Optional, Tuple, Dict

logger = logging.getLogger(__name__)

# === weapi 加密（从 netease_api.py 复制关键函数）===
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

def _rotl8(x, s):
    return ((x << s) | (x >> (8 - s))) & 0xFF

def _xtime(a):
    return ((a << 1) ^ 0x1B) & 0xFF if a & 0x80 else a << 1

def _build_sbox():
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
        x = q ^ _rotl8(q, 1) ^ _rotl8(q, 2) ^ _rotl8(q, 3) ^ _rotl8(q, 4)
        sbox[p] = x ^ 0x63
        if p == 1:
            break
    sbox[0] = 0x63
    return sbox

_SBOX = _build_sbox()

def _expand_key(key):
    w = [list(key[i:i + 4]) for i in range(0, 16, 4)]
    rcon = 1
    for i in range(4, 44):
        t = list(w[i - 1])
        if i % 4 == 0:
            t = t[1:] + t[:1]
            t = [_SBOX[b] for b in t]
            t[0] ^= rcon
            rcon = _xtime(rcon)
        w.append([w[i - 4][j] ^ t[j] for j in range(4)])
    return [sum(w[r * 4:r * 4 + 4], []) for r in range(11)]

def _encrypt_block(block, rks):
    s = [b ^ k for b, k in zip(block, rks[0])]
    for r in range(1, 11):
        s = [_SBOX[b] for b in s]
        s = [s[((i // 4 + i % 4) % 4) * 4 + i % 4] for i in range(16)]
        if r != 10:
            m = []
            for c in range(4):
                a = s[c * 4:c * 4 + 4]
                t = a[0] ^ a[1] ^ a[2] ^ a[3]
                m += [a[i] ^ t ^ _xtime(a[i] ^ a[(i + 1) % 4]) for i in range(4)]
            s = m
        s = [b ^ k for b, k in zip(s, rks[r])]
    return s

def _aes_cbc_encrypt(data: bytes, key: bytes, iv: bytes) -> bytes:
    pad = 16 - len(data) % 16
    data = data + bytes([pad]) * pad
    rks = _expand_key(key)
    prev = list(iv)
    out = bytearray()
    for i in range(0, len(data), 16):
        prev = _encrypt_block([b ^ p for b, p in zip(data[i:i + 16], prev)], rks)
        out += bytes(prev)
    return bytes(out)

def _weapi_encrypt(payload: Dict) -> Dict[str, str]:
    """weapi 加密"""
    text = json.dumps(payload).encode()
    alphabet = string.ascii_letters + string.digits
    secret = ''.join(secrets.choice(alphabet) for _ in range(16)).encode()
    first = base64.b64encode(_aes_cbc_encrypt(text, _WEAPI_PRESET_KEY, _WEAPI_IV))
    params = base64.b64encode(_aes_cbc_encrypt(first, secret, _WEAPI_IV)).decode()
    rs = pow(int(secret[::-1].hex(), 16), _WEAPI_PUB_E, _WEAPI_MODULUS)
    return {'params': params, 'encSecKey': format(rs, 'x').zfill(256)}

# === 解析 Set-Cookie ===
def _parse_set_cookies(set_cookie_headers, raw_cookie: str = "") -> Dict[str, str]:
    """提取 Cookie（只保留根路径的）"""
    jar = {}
    for header in set_cookie_headers or []:
        parts = [p.strip() for p in str(header).split(";") if p.strip()]
        if not parts or "=" not in parts[0]:
            continue
        name, _, value = parts[0].partition("=")
        name, value = name.strip(), value.strip()
        if not name or not value:
            continue

        # 检查 Path（只要根路径的）
        is_root_path = True
        for attr in parts[1:]:
            if attr.lower().startswith('path='):
                path = attr.split('=', 1)[1].strip()
                if path not in ('', '/'):
                    is_root_path = False
                    break

        if is_root_path:
            jar[name] = value

    # 合并原有 Cookie
    if raw_cookie:
        for part in str(raw_cookie).split(";"):
            k, sep, v = part.strip().partition("=")
            if sep and k and v:
                jar.setdefault(k, v)

    return jar

# === 网易云扫码登录流程 ===
def create_qr_session() -> Tuple[Optional[str], Optional[str], Optional[str]]:
    """创建扫码会话，返回 (unikey, qr_url, error)"""
    url = 'https://music.163.com/weapi/login/qrcode/unikey'
    payload = {'type': 1, 'csrf_token': ''}

    try:
        encrypted = _weapi_encrypt(payload)
        body = urllib.parse.urlencode(encrypted).encode()

        req = urllib.request.Request(url, data=body, method='POST')
        req.add_header('Content-Type', 'application/x-www-form-urlencoded')
        req.add_header('User-Agent', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
        req.add_header('Referer', 'https://music.163.com/')

        with urllib.request.urlopen(req, timeout=15) as resp:
            result = json.loads(resp.read())

        if result.get('code') != 200:
            return None, None, f"创建会话失败: {result.get('message', result.get('code'))}"

        unikey = result.get('unikey')
        if not unikey:
            return None, None, "未返回 unikey"

        qr_url = f"https://music.163.com/login?codekey={urllib.parse.quote(unikey, safe='')}"
        return unikey, qr_url, None

    except Exception as e:
        logger.error(f"创建二维码失败: {e}")
        return None, None, f"网络错误: {e}"

def poll_qr_session(unikey: str) -> Tuple[Optional[str], Optional[str], Optional[str]]:
    """轮询扫码状态，返回 (cookie, csrf, status)

    status: 'waiting' (等待扫码), 'scanned' (已扫描待确认),
            'confirmed' (确认成功), 'expired' (已过期), 'error' (错误)
    """
    url = 'https://music.163.com/weapi/login/qrcode/client/login'
    payload = {'key': str(unikey), 'type': 1, 'csrf_token': ''}

    try:
        encrypted = _weapi_encrypt(payload)
        body = urllib.parse.urlencode(encrypted).encode()

        req = urllib.request.Request(url, data=body, method='POST')
        req.add_header('Content-Type', 'application/x-www-form-urlencoded')
        req.add_header('User-Agent', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
        req.add_header('Referer', 'https://music.163.com/')

        with urllib.request.urlopen(req, timeout=15) as resp:
            result = json.loads(resp.read())
            set_cookie_headers = resp.headers.get_all('Set-Cookie') or []

        code = result.get('code')

        # 800: 二维码过期
        if code == 800:
            return None, None, 'expired'

        # 801: 等待扫码
        if code == 801:
            return None, None, 'waiting'

        # 802: 已扫码，等待确认
        if code == 802:
            return None, None, 'scanned'

        # 803: 登录成功
        if code == 803:
            # 解析 Set-Cookie 和返回的 cookie 字段
            parsed = _parse_set_cookies(set_cookie_headers, str(result.get('cookie') or ''))

            if not parsed.get('MUSIC_U'):
                return None, None, 'error'

            # 构建完整 Cookie（MUSIC_U 和 __csrf 放前面）
            ordered = []
            for key in ('MUSIC_U', '__csrf'):
                if key in parsed:
                    ordered.append(f'{key}={parsed[key]}')
            for key, val in parsed.items():
                if key not in ('MUSIC_U', '__csrf'):
                    ordered.append(f'{key}={val}')

            full_cookie = '; '.join(ordered)
            csrf = parsed.get('__csrf', '')

            return full_cookie, csrf, 'confirmed'

        # 其他错误
        return None, None, 'error'

    except Exception as e:
        logger.error(f"轮询扫码状态失败: {e}")
        return None, None, 'error'


def run_cli_qr_login(env_path: str) -> bool:
    """命令行扫码登录流程"""
    print("正在生成二维码...")
    unikey, qr_url, error = create_qr_session()

    if error:
        print(f"❌ {error}")
        return False

    # 显示二维码链接
    print("\n" + "="*60)
    print("请用网易云音乐 App 扫描此链接：")
    print(qr_url)
    print("="*60)
    print("\n⏳ 等待扫码确认...")

    max_attempts = 60  # 最多等待 60 * 2 = 120 秒
    for i in range(max_attempts):
        time.sleep(2)
        cookie, csrf, status = poll_qr_session(unikey)

        if status == 'waiting':
            if i % 5 == 0:  # 每 10 秒提示一次
                print("   等待扫码中...")
            continue

        if status == 'scanned':
            print("✓ 已扫码，请在手机上确认登录")
            continue

        if status == 'confirmed':
            print("✓ 登录成功！")
            # 保存到 .env
            save_cookie_to_env(env_path, cookie, csrf)
            return True

        if status == 'expired':
            print("❌ 二维码已过期，请重新运行")
            return False

        if status == 'error':
            print("❌ 登录失败")
            return False

    print("❌ 超时，请重试")
    return False

def save_cookie_to_env(env_path: str, cookie: str, csrf: str = "") -> str:
    """保存 Cookie 到 .env 文件"""
    import os
    from pathlib import Path

    env_path = Path(env_path)

    # 读取现有内容
    lines = []
    if env_path.exists():
        with open(env_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()

    # 更新或添加 NETEASE_COOKIE 和 NETEASE_CSRF
    cookie_found = False
    csrf_found = False

    for i, line in enumerate(lines):
        if line.startswith('NETEASE_COOKIE='):
            lines[i] = f'NETEASE_COOKIE={cookie}\n'
            cookie_found = True
        elif line.startswith('NETEASE_CSRF='):
            if csrf:
                lines[i] = f'NETEASE_CSRF={csrf}\n'
            else:
                lines[i] = ''  # 清空
            csrf_found = True

    if not cookie_found:
        lines.append(f'NETEASE_COOKIE={cookie}\n')
    if not csrf_found and csrf:
        lines.append(f'NETEASE_CSRF={csrf}\n')

    # 写回文件
    env_path.parent.mkdir(parents=True, exist_ok=True)
    with open(env_path, 'w', encoding='utf-8') as f:
        f.writelines(lines)

    # 设置权限（仅所有者可读写）
    try:
        os.chmod(env_path, 0o600)
    except:
        pass  # Windows 可能不支持

    logger.info(f"Cookie 已保存到 {env_path}")
    return str(env_path)

def run_cli_refresh_cookie(env_path: str) -> bool:
    """刷新已有 Cookie（续期）"""
    print("Cookie 刷新功能暂未实现")
    print("请使用 --init 重新扫码登录")
    return False
