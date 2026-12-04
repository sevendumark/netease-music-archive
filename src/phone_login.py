"""
手机验证码登录
比二维码更简单可靠
"""
import json
import logging
import hashlib
import http.client
from typing import Optional, Dict
from pathlib import Path
from urllib.parse import urlencode
from crypto import weapi_encrypt

logger = logging.getLogger(__name__)


def _make_request(endpoint: str, data: dict) -> Optional[dict]:
    """
    发送请求到网易云 API

    Args:
        endpoint: API 端点，如 '/api/sms/captcha/sent'
        data: 要加密的数据

    Returns:
        响应 JSON 或 None
    """
    try:
        # 加密数据
        encrypted = weapi_encrypt(data)

        # 构造请求体
        body = urlencode({
            'params': encrypted['params'],
            'encSecKey': encrypted['encSecKey']
        })

        # 准备请求头
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0',
            'Content-Type': 'application/x-www-form-urlencoded',
            'Accept': '*/*',
            'Accept-Encoding': 'gzip, deflate, br',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Origin': 'https://music.163.com',
            'Referer': 'https://music.163.com/',
        }

        # 发送请求
        conn = http.client.HTTPSConnection('music.163.com', timeout=30)
        conn.request('POST', endpoint, body=body, headers=headers)

        # 获取响应
        response = conn.getresponse()

        # 读取响应数据
        response_data = response.read()

        # 检查编码
        content_encoding = response.getheader('Content-Encoding', '')

        # 解压缩
        if content_encoding == 'br':
            try:
                import brotli
                response_data = brotli.decompress(response_data)
            except ImportError:
                logger.warning("brotli 库未安装，跳过 Brotli 解压缩")
        elif content_encoding == 'gzip':
            import gzip
            response_data = gzip.decompress(response_data)

        # 解析 JSON
        result = json.loads(response_data.decode('utf-8'))

        # 保存 Cookie
        cookies = {}
        for cookie in response.getheader('Set-Cookie', '').split(','):
            if '=' in cookie:
                parts = cookie.split(';')[0].strip()
                if '=' in parts:
                    key, value = parts.split('=', 1)
                    cookies[key] = value

        result['_cookies'] = cookies

        conn.close()
        return result

    except Exception as e:
        logger.error(f"请求失败: {e}")
        return None


def send_captcha(phone: str, country_code: str = '86') -> bool:
    """
    发送验证码到手机

    Args:
        phone: 手机号
        country_code: 国家代码，默认 86（中国）

    Returns:
        是否成功
    """
    try:
        data = {
            'ctcode': country_code,
            'cellphone': phone,
            'csrf_token': ''
        }

        logger.info(f"发送验证码到 +{country_code} {phone}")
        result = _make_request('/weapi/sms/captcha/sent', data)

        if not result:
            logger.error("发送验证码失败: 网络错误")
            return False

        if result.get('code') == 200:
            logger.info("✓ 验证码已发送")
            return True
        else:
            logger.error(f"发送验证码失败: {result}")
            return False

    except Exception as e:
        logger.error(f"发送验证码异常: {e}")
        return False


def login_with_captcha(phone: str, captcha: str, country_code: str = '86') -> Optional[Dict[str, str]]:
    """
    使用验证码登录

    Args:
        phone: 手机号
        captcha: 验证码
        country_code: 国家代码

    Returns:
        Cookie 字典或 None
    """
    try:
        data = {
            'type': '1',
            'https': 'true',
            'phone': phone,
            'countrycode': country_code,
            'captcha': captcha,
            'remember': 'true'
        }

        logger.info(f"使用验证码登录: +{country_code} {phone}")
        logger.debug(f"登录参数: {data}")
        result = _make_request('/weapi/w/login/cellphone', data)
        logger.debug(f"登录响应: {result}")

        if not result:
            logger.error("登录失败: 网络错误")
            return None

        code = result.get('code')

        if code == 200:
            logger.info("✓ 登录成功")
            cookies = result.get('_cookies', {})

            if 'MUSIC_U' not in cookies:
                logger.warning("登录成功但未获取到 MUSIC_U")
                logger.debug(f"响应: {result}")

            return cookies

        elif code == 503:
            logger.error("验证码错误")
            return None
        elif code == 400:
            logger.error("参数错误或验证码已过期")
            return None
        else:
            logger.error(f"登录失败: {result}")
            return None

    except Exception as e:
        logger.error(f"登录异常: {e}")
        return None


def interactive_phone_login(cookie_file: Path) -> bool:
    """
    交互式手机验证码登录

    Returns:
        是否成功
    """
    print("\n" + "=" * 60)
    print("手机验证码登录")
    print("=" * 60)
    print()

    try:
        # 输入手机号
        phone = input("请输入手机号: ").strip()

        if not phone:
            print("❌ 手机号不能为空")
            return False

        # 发送验证码
        print("\n正在发送验证码...")
        if not send_captcha(phone):
            print("❌ 发送验证码失败")
            return False

        print("✅ 验证码已发送到你的手机")

        # 输入验证码
        captcha = input("\n请输入验证码: ").strip()

        if not captcha:
            print("❌ 验证码不能为空")
            return False

        # 登录
        print("\n正在登录...")
        cookies = login_with_captcha(phone, captcha)

        if not cookies:
            print("❌ 登录失败")
            return False

        # 保存 Cookie
        cookie_file.parent.mkdir(parents=True, exist_ok=True)
        with open(cookie_file, 'w', encoding='utf-8') as f:
            json.dump(cookies, f, indent=2, ensure_ascii=False)

        print(f"\n✅ 登录成功！Cookie 已保存到 {cookie_file}")

        if 'MUSIC_U' in cookies:
            print(f"✓ MUSIC_U: {cookies['MUSIC_U'][:20]}...")

        return True

    except KeyboardInterrupt:
        print("\n\n已取消")
        return False
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        return False


if __name__ == '__main__':
    # 测试
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] %(message)s'
    )

    cookie_file = Path('data/cookie.json')
    interactive_phone_login(cookie_file)
