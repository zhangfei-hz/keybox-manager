#!/usr/bin/env python3
"""
keybox.py - AES-256-GCM 加密保险箱
跨平台密钥管理，macOS/Windows 通用

用法:
  python3 keybox.py init                    # 设置主密码（首次使用）
  python3 keybox.py set <key> <value>       # 存入密钥
  python3 keybox.py get <key>               # 读取密钥
  python3 keybox.py list                    # 列出所有key名称
  python3 keybox.py delete <key>            # 删除密钥
  python3 keybox.py change-password         # 修改主密码
"""

import os
import sys
import json
import base64
import hashlib
import getpass
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

# 配置
SECRETS_DIR = Path(__file__).parent / ".secrets"
SECRETS_FILE = SECRETS_DIR / "vault.enc"
SALT_FILE = SECRETS_DIR / "salt.bin"
ITERATIONS = 600_000  # PBKDF2迭代次数

def _ensure_dir():
    SECRETS_DIR.mkdir(exist_ok=True)

def _load_salt():
    if SALT_FILE.exists():
        return SALT_FILE.read_bytes()
    salt = os.urandom(32)
    SALT_FILE.write_bytes(salt)
    return salt

def _derive_key(password: str, salt: bytes) -> bytes:
    return hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, ITERATIONS, dklen=32)

def _encrypt(value: str, key: bytes) -> str:
    nonce = os.urandom(12)
    aesgcm = AESGCM(key)
    ct = aesgcm.encrypt(nonce, value.encode('utf-8'), None)
    return base64.b64encode(nonce + ct).decode('ascii')

def _decrypt(token: str, key: bytes) -> str:
    data = base64.b64decode(token)
    nonce, ct = data[:12], data[12:]
    aesgcm = AESGCM(key)
    return aesgcm.decrypt(nonce, ct, None).decode('utf-8')

def _load_vault():
    if not SECRETS_FILE.exists():
        return {}
    return json.loads(SECRETS_FILE.read_text('utf-8'))

def _save_vault(vault):
    _ensure_dir()
    SECRETS_FILE.write_text(json.dumps(vault, indent=2, ensure_ascii=False), 'utf-8')

def _ask_password(confirm=False):
    # 优先从环境变量读取（供Agent程序化调用）
    env_pw = os.environ.get('KEYBOX_PASSWORD')
    if env_pw:
        if not env_pw.strip():
            print("❌ 密码不能为空")
            sys.exit(1)
        return env_pw.strip()
    pw = getpass.getpass("🔑 主密码: ")
    if not pw:
        print("❌ 密码不能为空")
        sys.exit(1)
    if confirm:
        pw2 = getpass.getpass("🔑 确认密码: ")
        if pw != pw2:
            print("❌ 两次密码不一致")
            sys.exit(1)
    return pw

def cmd_init(args=None):
    if SECRETS_FILE.exists():
        print("⚠️  保险箱已存在。如需重置，请先删除 .secrets/ 目录")
        sys.exit(1)
    _ask_password(confirm=True)
    _load_salt()
    _save_vault({})
    print("✅ 保险箱初始化成功")

def cmd_set(args):
    if len(args) < 2:
        print("用法: keybox.py set <key> <value>")
        sys.exit(1)
    key_name, value = args[0], args[1]
    pw = _ask_password()
    salt = _load_salt()
    aes_key = _derive_key(pw, salt)
    vault = _load_vault()
    vault[key_name] = _encrypt(value, aes_key)
    _save_vault(vault)
    print(f"✅ 已存储: {key_name}")

def cmd_get(args):
    if len(args) < 1:
        print("用法: keybox.py get <key>")
        sys.exit(1)
    key_name = args[0]
    pw = _ask_password()
    salt = _load_salt()
    aes_key = _derive_key(pw, salt)
    vault = _load_vault()
    if key_name not in vault:
        print(f"❌ 未找到: {key_name}")
        sys.exit(1)
    print(_decrypt(vault[key_name], aes_key))

def cmd_list(args):
    vault = _load_vault()
    if not vault:
        print("（保险箱为空）")
    else:
        for k in vault:
            print(f"  🔑 {k}")

def cmd_delete(args):
    if len(args) < 1:
        print("用法: keybox.py delete <key>")
        sys.exit(1)
    key_name = args[0]
    pw = _ask_password()
    salt = _load_salt()
    aes_key = _derive_key(pw, salt)
    vault = _load_vault()
    if key_name not in vault:
        print(f"❌ 未找到: {key_name}")
        sys.exit(1)
    _decrypt(vault[key_name], aes_key)  # 验证密码
    del vault[key_name]
    _save_vault(vault)
    print(f"✅ 已删除: {key_name}")

def cmd_change_password(args):
    vault = _load_vault()
    if not vault:
        print("保险箱为空，无需修改密码")
        return
    old_pw = getpass.getpass("🔑 旧密码: ")
    salt = _load_salt()
    old_key = _derive_key(old_pw, salt)
    # 验证旧密码
    for k, v in vault.items():
        try:
            _decrypt(v, old_key)
        except Exception:
            print("❌ 旧密码错误")
            sys.exit(1)
        break
    new_pw = _ask_password(confirm=True)
    new_key = _derive_key(new_pw, salt)
    new_vault = {k: _encrypt(_decrypt(v, old_key), new_key) for k, v in vault.items()}
    _save_vault(new_vault)
    print("✅ 密码修改成功")

COMMANDS = {
    'init': cmd_init,
    'set': cmd_set,
    'get': cmd_get,
    'list': cmd_list,
    'delete': cmd_delete,
    'change-password': cmd_change_password,
}

def main():
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print(__doc__)
        sys.exit(1)
    COMMANDS[sys.argv[1]](sys.argv[2:])

if __name__ == '__main__':
    main()
