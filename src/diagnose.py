#!/usr/bin/env python3
"""
Cookie 诊断工具 - 测试网易云 Cookie 是否有效
"""
import json
import urllib.request
import urllib.parse

def test_cookie(cookie_str):
    """测试 Cookie 是否有效"""
    print("=== 网易云 Cookie 诊断 ===\n")

    # 1. 检查格式
    print(f"1. Cookie 长度: {len(cookie_str)} 字符")

    if '=' not in cookie_str:
        print("   ⚠️  警告: Cookie 中没有 '='，这不是标准格式")
        print("   ℹ️  你可能只粘贴了 MUSIC_U 的值，需要完整的 Cookie 字符串")
        print("\n正确获取方式：")
        print("   1. 打开 https://music.163.com 并登录")
        print("   2. F12 > Network > 刷新页面")
        print("   3. 点击任意请求 > Request Headers")
        print("   4. 找到 'Cookie:' 开头的那一整行（很长）")
        print("   5. 复制整行内容（包含多个 key=value）\n")
        return False

    # 解析 Cookie
    jar = {}
    for part in cookie_str.split(';'):
        if '=' in part:
            key, value = part.strip().split('=', 1)
            jar[key.strip()] = value.strip()

    print(f"   包含 {len(jar)} 个字段:")
    for key in sorted(jar.keys())[:10]:  # 只显示前10个
        value_preview = jar[key][:20] + '...' if len(jar[key]) > 20 else jar[key]
        print(f"      {key} = {value_preview}")

    # 2. 检查关键字段
    print("\n2. 关键字段检查:")
    has_music_u = 'MUSIC_U' in jar
    has_csrf = '__csrf' in jar

    print(f"   MUSIC_U: {'✓ 存在' if has_music_u else '✗ 缺失（必需）'}")
    print(f"   __csrf:  {'✓ 存在' if has_csrf else '⚠️  缺失（写操作需要）'}")

    if not has_music_u:
        print("\n   ❌ 缺少 MUSIC_U，无法登录")
        return False

    # 3. 测试登录状态
    print("\n3. 测试登录状态...")

    headers = {
        'Cookie': cookie_str,
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'Referer': 'https://music.163.com/',
    }

    # 尝试多个接口
    test_urls = [
        ('账号信息', '/api/w/nuser/account/get'),
        ('用户详情', '/api/nuser/account/get'),
    ]

    for name, path in test_urls:
        url = f'https://music.163.com{path}'
        try:
            req = urllib.request.Request(url, headers=headers, method='GET')
            with urllib.request.urlopen(req, timeout=10) as resp:
                result = json.loads(resp.read())
                code = result.get('code')

                if code == 200:
                    # 提取 UID
                    account = result.get('account') or {}
                    profile = result.get('profile') or {}
                    uid = account.get('id') or profile.get('userId')
                    nickname = profile.get('nickname') or account.get('userName') or '未知'

                    print(f"   ✓ {name}: 成功")
                    if uid:
                        print(f"      用户 ID: {uid}")
                        print(f"      昵称: {nickname}")
                        return True
                else:
                    print(f"   ✗ {name}: 失败 (code {code})")
        except Exception as e:
            print(f"   ✗ {name}: 错误 ({e})")

    print("\n   ❌ 所有接口都失败了，Cookie 可能已过期")
    return False

if __name__ == '__main__':
    import os
    from pathlib import Path

    # 加载 .env
    env_path = Path(__file__).parent / '.env'
    if env_path.exists():
        with open(env_path, 'r', encoding='utf-8') as f:
            for line in f:
                if line.strip().startswith('NETEASE_COOKIE='):
                    cookie = line.strip().split('=', 1)[1]
                    test_cookie(cookie)
                    break
    else:
        print("未找到 .env 文件")
        print("请先运行: python netease_snapshot.py --init")
