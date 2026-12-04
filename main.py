#!/usr/bin/env python3
"""
网易云音乐存档工具 - 主入口
"""
import sys
import argparse
from pathlib import Path

# 添加 src 到 Python 路径
sys.path.insert(0, str(Path(__file__).parent))

from qrlogin import run_cli_qr_login
from phone_login import interactive_phone_login
from netease_snapshot import (
    snapshot_liked,
    snapshot_recent_plays,
    snapshot_daily_recommend,
    snapshot_private_radar,
    snapshot_charts,
    load_env
)


def cmd_init(args):
    """初始化：选择登录方式"""
    print("=" * 60)
    print("网易云音乐存档工具 - 初始化")
    print("=" * 60)

    cookie_file = Path('data/cookie.json').absolute()

    if cookie_file.exists():
        print(f"\n⚠️  Cookie 文件已存在: {cookie_file}")
        answer = input("是否重新登录？(y/N): ").strip().lower()
        if answer not in ('y', 'yes'):
            print("取消操作")
            return 0

    # 选择登录方式
    print("\n请选择登录方式：")
    print("1. 手机验证码登录（推荐，最稳定）")
    print("2. 二维码扫码登录")

    choice = input("\n请输入选项 (1/2): ").strip()

    success = False

    if choice == '1':
        # 手机验证码登录
        success = interactive_phone_login(cookie_file)
    elif choice == '2':
        # 二维码登录（保留旧方式，但可能遇到 8821 风控）
        env_path = Path(args.env or ".env").absolute()
        success = run_cli_qr_login(str(env_path))
        if success:
            cookie_file = env_path
    else:
        print("❌ 无效选项")
        return 1

    if success:
        print("\n" + "=" * 60)
        print("✅ 初始化完成！")
        print("=" * 60)
        print(f"Cookie 已保存到: {cookie_file}")
        print("\n下一步: 运行 `python src/main.py snapshot` 创建存档")
        return 0
    else:
        print("\n❌ 初始化失败")
        return 1


def cmd_snapshot(args):
    """创建快照存档"""
    print("=" * 60)
    print("网易云音乐存档工具 - 创建快照")
    print("=" * 60)

    # 优先使用 cookie.json，其次 .env
    cookie_file = Path('data/cookie.json').absolute()
    env_path = Path(args.env or ".env").absolute()

    if cookie_file.exists():
        print(f"\n📁 使用 Cookie 文件: {cookie_file}")
        # 不需要加载环境变量，直接传递 cookie_file 给 snapshot 函数
    elif env_path.exists():
        print(f"\n📁 使用配置文件: {env_path}")
        load_env(str(env_path))
        cookie_file = None
    else:
        print(f"\n❌ 找不到 Cookie 文件或配置文件")
        print(f"   检查过: {cookie_file}")
        print(f"   检查过: {env_path}")
        print("\n请先运行: python src/main.py init")
        return 1

    print("🚀 开始创建快照...\n")

    try:
        # 执行各类快照
        tasks = [
            ("我喜欢的音乐", lambda: snapshot_liked(cookie_file)),
            ("最近播放", lambda: snapshot_recent_plays(cookie_file)),
            ("每日推荐", lambda: snapshot_daily_recommend(cookie_file)),
            ("私人漫游", lambda: snapshot_private_radar(cookie_file)),
            ("排行榜", lambda: snapshot_charts(cookie_file)),
        ]

        success_count = 0
        failed_count = 0

        for name, func in tasks:
            print(f"\n📊 {name}...")
            try:
                func()
                print(f"   ✅ 完成")
                success_count += 1
            except Exception as e:
                print(f"   ❌ 失败: {e}")
                failed_count += 1

        print("\n" + "=" * 60)
        if failed_count == 0:
            print("✅ 所有快照创建完成！")
        else:
            print(f"⚠️  完成 {success_count} 个，失败 {failed_count} 个")
        print("=" * 60)
        print("📂 存档位置: data/snapshots/")
        return 0 if failed_count == 0 else 1

    except KeyboardInterrupt:
        print("\n\n⚠️  用户中断")
        return 130
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        import traceback
        traceback.print_exc()
        return 1


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="网易云音乐存档工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python src/main.py init              # 扫码登录
  python src/main.py snapshot          # 创建快照
  python src/main.py snapshot --env .env.backup  # 使用指定的配置文件
        """
    )

    subparsers = parser.add_subparsers(dest='command', help='子命令')

    # init 命令
    init_parser = subparsers.add_parser('init', help='初始化（登录）')
    init_parser.add_argument('--env', default='.env', help='配置文件路径（默认: .env）')
    init_parser.set_defaults(func=cmd_init)

    # snapshot 命令
    snapshot_parser = subparsers.add_parser('snapshot', help='创建快照存档')
    snapshot_parser.add_argument('--env', default='.env', help='配置文件路径（默认: .env）')
    snapshot_parser.set_defaults(func=cmd_snapshot)

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 1

    return args.func(args)


if __name__ == '__main__':
    sys.exit(main())
