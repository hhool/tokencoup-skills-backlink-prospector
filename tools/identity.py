#!/usr/bin/env python3
"""统一身份配置读取：邮箱 / 应用专用密码 / 站点信息。

站点注册表是本模块唯一真相源。每站一个 ~/.sextant/<site>-gmail.env（600），
按 R-528「一站一发件人」不得跨站混用。

选择站点（按优先级）：
  1) 函数调用显式传 site="kidstravellab"
  2) 环境变量 MAIL_SITE=kidstravellab（进程级，供未加 --site 的工具使用）

未指定时默认 kidstravellab（当前主站）；旧站 poki2 需显式 --site poki2
或 MAIL_SITE=poki2。未知站点直接抛 ValueError，绝不静默回退到默认站点——
回退会用错邮箱收信，比报错更危险。

凭据优先级：环境变量 <PREFIX>_GMAIL_* > 对应 env 文件 > 内置默认地址。
密码没有内置默认值，缺失必须显式报错。

用法：
  from identity import identity, require_password
  ident = identity()                         # 跟随 MAIL_SITE，默认 poki2
  ident = identity(site="kidstravellab")     # 显式指定
  MAIL_SITE=kidstravellab python3 mail_verify.py --list
"""
import os
import re

# site -> (env 文件, 环境变量前缀, 兜底地址)
SITES = {
    "poki2": (
        os.path.expanduser("~/.sextant/poki2-gmail.env"),
        "POKI2_GMAIL",
        "poki2.online@gmail.com",
    ),
    "kidstravellab": (
        os.path.expanduser("~/.sextant/kidstravellab-gmail.env"),
        "KIDSTRAVELLAB_GMAIL",
        "kidstravellab@gmail.com",
    ),
}
DEFAULT_SITE = "kidstravellab"
# 兼容旧 import（mail_verify.py 曾 from identity import ENV_FILE）。
ENV_FILE = SITES[DEFAULT_SITE][0]


def resolve_site(site=None):
    """规范站点名；未知站点抛 ValueError（不回退）。"""
    key = str(site or os.environ.get("MAIL_SITE") or DEFAULT_SITE).strip().lower()
    if key not in SITES:
        raise ValueError("未知邮件站点 %r；可选：%s" % (key, ", ".join(sorted(SITES))))
    return key


def env_file_for(site=None):
    return SITES[resolve_site(site)][0]


def _parse(path):
    out = {}
    if not path or not os.path.exists(path):
        return out
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            m = re.match(r'(?:export\s+)?([A-Z0-9_]+)\s*=\s*["\']?([^"\']*)["\']?\s*$', line)
            if m:
                out[m.group(1)] = m.group(2).strip()
    return out


def identity(site=None):
    key = resolve_site(site)
    env_file, prefix, default_address = SITES[key]
    f = _parse(env_file)
    email = (os.environ.get(prefix + "_ADDRESS")
             or f.get(prefix + "_ADDRESS") or default_address).strip()
    password = (os.environ.get(prefix + "_APP_PASSWORD")
                or f.get(prefix + "_APP_PASSWORD") or "").strip()
    return {
        "site": key,
        "email": email,
        "password": password,
        "has_password": bool(password),
        "env_file": env_file,
        "env_file_exists": os.path.exists(env_file),
        "env_prefix": prefix,
    }


def require_password(site=None):
    """返回 (ident, None) 或 (ident, 错误说明)。"""
    ident = identity(site)
    if ident["has_password"]:
        return ident, None
    prefix = ident["env_prefix"]
    msg = ("缺少 %s 站点的 Gmail 应用专用密码。\n"
           "  文件：%s\n"
           "  填写：export %s_APP_PASSWORD=\"16位应用专用密码\"\n"
           "  权限：chmod 600 %s\n"
           "  邮箱地址已配置为：%s" % (
               ident["site"], ident["env_file"], prefix,
               ident["env_file"], ident["email"]))
    return ident, msg


if __name__ == "__main__":
    i = identity()
    print("站点：%s" % i["site"])
    print("邮箱地址：%s" % i["email"])
    print("配置文件：%s（%s）" % (
        i["env_file"], "存在" if i["env_file_exists"] else "不存在"))
    print("应用专用密码：%s" % ("已配置" if i["has_password"] else "未配置"))
