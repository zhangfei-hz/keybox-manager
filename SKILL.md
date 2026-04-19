# keybox-manager

AES-256-GCM 加密保险箱，跨平台密钥管理。

## 用途

当用户需要：
1. 存储API Key、密码等敏感信息
2. 安全管理密钥（不写明文到文件）
3. 跨平台使用（macOS/Windows）

## 功能

- `init` - 初始化保险箱（设置主密码）
- `set <key> <value>` - 存入密钥
- `get <key>` - 读取密钥
- `list` - 列出所有key名称
- `delete <key>` - 删除密钥
- `change-password` - 修改主密码

## 使用方法

### 首次使用

```bash
# 初始化（设置主密码）
python3 scripts/keybox.py init
```

### 存储密钥

```bash
# 方式1：命令行参数
python3 scripts/keybox.py set openai-api-key sk-xxxxx

# 方式2：环境变量（推荐，避免命令行历史泄露）
export KEYBOX_PASSWORD="你的主密码"
python3 scripts/keybox.py set openai-api-key sk-xxxxx
```

### 读取密钥

```bash
# 方式1：交互输入密码
python3 scripts/keybox.py get openai-api-key

# 方式2：环境变量
export KEYBOX_PASSWORD="你的主密码"
python3 scripts/keybox.py get openai-api-key
```

### 在代码中使用

```python
import os
import subprocess

# 设置主密码（从环境变量或配置获取）
os.environ['KEYBOX_PASSWORD'] = 'your-master-password'

# 读取密钥
result = subprocess.run(
    ['python3', 'scripts/keybox.py', 'get', 'openai-api-key'],
    capture_output=True, text=True
)
api_key = result.stdout.strip()
```

### 在文件中引用密钥

文件中只写代号，不写明文：

```markdown
# 配置
API_KEY: [KEYCHAIN:openai-api-key]
```

## 安全特性

1. **AES-256-GCM 加密** - 军用级别加密
2. **PBKDF2 密钥派生** - 60万次迭代，防暴力破解
3. **无明文存储** - 文件中只存加密后的密文
4. **跨平台** - macOS/Windows 通用
5. **环境变量支持** - 避免密码出现在命令行历史

## 文件结构

```
keybox-manager/
├── SKILL.md
├── scripts/
│   └── keybox.py
├── .secrets/          # 自动创建
│   ├── vault.enc      # 加密保险箱
│   └── salt.bin       # 盐值
└── _meta.json
```

## 依赖

- Python 3.7+
- cryptography 库：`pip install cryptography`

## 注意事项

1. **主密码丢失无法恢复** - 请妥善保管主密码
2. **首次使用必须 init** - 设置主密码后才能存取密钥
3. **环境变量优先** - Agent程序调用时推荐使用 `KEYBOX_PASSWORD` 环境变量

## 示例场景

### Agent存储API Key

```python
# 存储新获取的API Key
os.environ['KEYBOX_PASSWORD'] = master_password
subprocess.run([
    'python3', 'scripts/keybox.py', 'set',
    'brave-search-api-key', 'BSA-xxxxx'
])
```

### Agent读取API Key

```python
# 读取已存储的API Key
os.environ['KEYBOX_PASSWORD'] = master_password
result = subprocess.run([
    'python3', 'scripts/keybox.py', 'get',
    'brave-search-api-key'
], capture_output=True, text=True)
api_key = result.stdout.strip()
```
