#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
项目功能测试脚本 - 验证所有模块导入和基本功能
"""
import sys
from pathlib import Path

def test_imports():
    """测试所有模块导入"""
    print("=" * 60)
    print("Test 1: Module Imports")
    print("=" * 60)

    try:
        # 添加 src 到路径
        sys.path.insert(0, str(Path(__file__).parent / 'src'))

        print("[*] Importing crypto...")
        from crypto import weapi_encrypt
        print("[+] weapi_encrypt function available")

        print("[*] Importing phone_login...")
        from phone_login import interactive_phone_login, send_captcha, login_with_captcha
        print("[+] interactive_phone_login function available")
        print("[+] send_captcha function available")
        print("[+] login_with_captcha function available")

        print("[*] Importing netease_api...")
        from netease_api import NetEaseSession
        print("[+] NetEaseSession class available")

        print("[*] Importing storage...")
        from storage import MusicStorage, generate_song_markdown
        print("[+] MusicStorage class available")
        print("[+] generate_song_markdown function available")

        print("[*] Importing netease_snapshot...")
        from netease_snapshot import (
            snapshot_liked,
            snapshot_recent_plays,
            snapshot_daily_recommend,
            snapshot_private_radar,
            snapshot_charts
        )
        print("[+] All snapshot functions available")

        print("\n[OK] All modules imported successfully!")
        return True

    except Exception as e:
        print(f"\n[ERROR] Import failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_crypto():
    """测试加密模块"""
    print("\n" + "=" * 60)
    print("Test 2: Crypto Functions")
    print("=" * 60)

    try:
        sys.path.insert(0, str(Path(__file__).parent / 'src'))
        from crypto import weapi_encrypt

        test_data = {"test": "data"}
        result = weapi_encrypt(test_data)

        assert 'params' in result, "Missing 'params' in result"
        assert 'encSecKey' in result, "Missing 'encSecKey' in result"

        print(f"[+] weapi_encrypt encryption successful")
        print(f"    - params length: {len(result['params'])}")
        print(f"    - encSecKey length: {len(result['encSecKey'])}")

        print("\n[OK] Crypto tests passed!")
        return True

    except Exception as e:
        print(f"\n[ERROR] Crypto test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_storage():
    """测试存储模块"""
    print("\n" + "=" * 60)
    print("Test 3: Storage Functions")
    print("=" * 60)

    try:
        sys.path.insert(0, str(Path(__file__).parent / 'src'))
        from storage import MusicStorage, generate_song_markdown

        # 测试 Markdown 生成
        test_song = {
            'id': 123456,
            'name': 'Test Song',
            'artists': ['Artist 1', 'Artist 2'],
            'album': 'Test Album',
            'duration': 240,
            'year': 2024
        }

        markdown = generate_song_markdown(test_song, sources=['test'])

        assert '---' in markdown, "Missing YAML frontmatter"
        assert 'netease_id: 123456' in markdown, "Missing netease_id"
        assert '# Test Song' in markdown, "Missing song title"
        assert 'https://music.163.com' in markdown, "Missing Netease link"

        print("[+] Markdown generation successful")
        print(f"    - File size: {len(markdown)} characters")
        print(f"    - Includes frontmatter: Yes")
        print(f"    - Includes song link: Yes")

        # 测试存储初始化
        storage = MusicStorage(Path('data/test'))
        print(f"[+] MusicStorage initialized")
        print(f"    - Songs dir: {storage.songs_dir}")
        print(f"    - Snapshots dir: {storage.snapshots_dir}")

        print("\n[OK] Storage tests passed!")
        return True

    except Exception as e:
        print(f"\n[ERROR] Storage test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_dependencies():
    """测试依赖库"""
    print("\n" + "=" * 60)
    print("Test 4: Dependencies")
    print("=" * 60)

    dependencies = {
        'pycryptodome': 'Crypto',
        'brotli': 'brotli',
    }

    all_ok = True
    for package, import_name in dependencies.items():
        try:
            __import__(import_name)
            print(f"[+] {package} is installed")
        except ImportError:
            print(f"[!] {package} is NOT installed (run: pip install {package})")
            all_ok = False

    if all_ok:
        print("\n[OK] All dependencies installed!")
    else:
        print("\n[WARN] Some dependencies missing")

    return all_ok


def main():
    print("\n")
    print("=" * 60)
    print("Netease Music Archive Tool v2.0 - Project Test")
    print("=" * 60)

    results = {
        "Module Imports": test_imports(),
        "Crypto Functions": test_crypto(),
        "Storage Functions": test_storage(),
        "Dependencies": test_dependencies(),
    }

    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)

    for test_name, result in results.items():
        status = "[OK]" if result else "[FAIL]"
        print(f"{test_name}: {status}")

    all_passed = all(results.values())

    print("\n" + "=" * 60)
    if all_passed:
        print("[OK] All tests passed! Project is ready to use")
        print("\nNext steps:")
        print("  1. Run: python src/main.py init")
        print("  2. Run: python src/main.py snapshot")
    else:
        print("[ERROR] Some tests failed - check errors above")
    print("=" * 60 + "\n")

    return 0 if all_passed else 1


if __name__ == '__main__':
    sys.exit(main())
