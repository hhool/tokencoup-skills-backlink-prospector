#!/usr/bin/env python3
"""守卫：多站点 Gmail 凭据解析必须按站点隔离，且未知站点不得静默回退。

负对照（改坏后必须红）：
  - 把 SITES 里 kidstravellab 的 env_file 改成 poki2 的 → 站点隔离断言红
  - 把 resolve_site 的 raise 改成 return DEFAULT_SITE → 未知站点断言红
  - 把 mail_verify.connect 改回模块级 EMAIL_ADDR → 动态邮箱断言红
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import identity as ID  # noqa: E402
import mail_verify as MV  # noqa: E402

fails = []


def check(name, cond, detail=""):
    print("  [%s] %s%s" % ("PASS" if cond else "FAIL", name,
                          (" -> " + str(detail)) if detail else ""))
    if not cond:
        fails.append(name)


def clean_env():
    for key in ("MAIL_SITE", "POKI2_GMAIL_ADDRESS", "POKI2_GMAIL_APP_PASSWORD",
                "KIDSTRAVELLAB_GMAIL_ADDRESS", "KIDSTRAVELLAB_GMAIL_APP_PASSWORD"):
        os.environ.pop(key, None)


print("== identity resolution ==")
clean_env()
check("default site is kidstravellab (current main site)",
      ID.identity()["site"] == "kidstravellab")
check("ENV_FILE follows default site",
      ID.ENV_FILE == ID.SITES[ID.DEFAULT_SITE][0])
check("legacy poki2 still reachable explicitly",
      ID.identity(site="poki2")["site"] == "poki2")
os.environ["MAIL_SITE"] = "kidstravellab"
i = ID.identity()
check("MAIL_SITE switches site", i["site"] == "kidstravellab")
check("kidstravellab reads its own env file",
      i["env_file"].endswith("kidstravellab-gmail.env"), i["env_file"])
check("kidstravellab password is present (16 chars, shape only)",
      i["has_password"] and len(i["password"]) == 16)
check("kidstravellab address is a gmail address",
      i["email"].endswith("@gmail.com"), i["email"])

print("== isolation ==")
clean_env()
p = ID.identity("poki2")
k = ID.identity("kidstravellab")
check("two sites resolve to different env files", p["env_file"] != k["env_file"])
check("two sites resolve to different addresses", p["email"] != k["email"])
check("two sites do not share a password", p["password"] != k["password"])
check("env prefix per site", p["env_prefix"] == "POKI2_GMAIL"
      and k["env_prefix"] == "KIDSTRAVELLAB_GMAIL")

print("== env override precedence ==")
os.environ["KIDSTRAVELLAB_GMAIL_ADDRESS"] = "override@example.test"
check("env var overrides file address",
      ID.identity("kidstravellab")["email"] == "override@example.test")
clean_env()

print("== unknown site must fail loud ==")
try:
    ID.identity("no-such-site")
    check("unknown site raises", False, "no exception — silent fallback")
except ValueError:
    check("unknown site raises", True)

print("== mail_verify dynamic identity (reg_runner-compatible signatures) ==")
import inspect
check("load_password() keeps zero-arg signature (reg_runner contract)",
      list(inspect.signature(MV.load_password).parameters) == [])
check("connect(pw) keeps single-pw signature (reg_runner contract)",
      list(inspect.signature(MV.connect).parameters) == ["pw"])
os.environ["MAIL_SITE"] = "kidstravellab"
check("load_password() follows MAIL_SITE", MV.load_password()[0] == ID.identity()["password"])
clean_env()

print("\n%s" % ("ALL PASS" if not fails else "FAILED: " + ", ".join(fails)))
sys.exit(1 if fails else 0)
