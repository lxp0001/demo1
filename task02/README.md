# 任务 2 用户登录

这是一个用于本地验收的登录闭环，包含登录表单、Python 后端验证、受保护页面、当前用户显示和退出登录。

## 环境与安装

- Python 3.12 或更高版本
- 前端使用原生 HTML、CSS 和 JavaScript
- 后端只使用 Python 标准库，没有第三方依赖

在 `task02/` 目录运行以下命令。

```bash
cd /workspace/repository/task02
bash ./install.sh
```

安装脚本会检查 Python 版本。Windows PowerShell 下可运行 `python --version` 检查环境。项目只使用标准库，无需安装第三方包。

## 演示账号

- 演示用户名为 `test`
- 演示密码为 `123456`

这组公开凭据仅用于本地演示。不要用于其他系统。

## 启动

服务端启动时会在 `task02/` 目录运行以下命令。

```bash
bash ./start.sh
```

安装和启动脚本会切换到自身所在目录，从仓库根目录或 `task02/` 调用都能正常使用相对路径。

前端默认地址为 `http://127.0.0.1:20003/`，后端 API 默认地址为 `http://127.0.0.1:30003/`。Windows PowerShell 可在 `task02/` 目录运行以下命令。

```powershell
python backend/start_all.py
```

启动后打开前端地址即可登录。按 `Ctrl+C` 停止两个服务。可通过 `FRONTEND_PORT` 和 `BACKEND_PORT` 环境变量更改监听端口。服务默认只监听本机地址。

## 接口

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `POST` | `http://127.0.0.1:30003/api/login` | 接收 JSON 用户名和密码，成功后设置会话 Cookie |
| `GET` | `http://127.0.0.1:30003/api/me` | 返回当前登录用户，未登录时返回 `401` |
| `POST` | `http://127.0.0.1:30003/api/logout` | 删除当前会话并清除 Cookie |
| `GET` | `http://127.0.0.1:20003/app` | 受保护页面，未登录时重定向到登录页 |

发送到后端 `/api/login` 的登录请求示例。

```json
{"username":"test","password":"123456"}
```

账号不存在和密码错误使用相同提示。空输入会收到明确提示。登录按钮在请求期间禁用，避免重复点击。网络或接口异常会在页面显示可恢复的错误提示。

前端通过带凭据的请求访问后端。后端只允许默认前端端口 `20003` 的 `localhost` 和 `127.0.0.1` 来源，并处理 JSON 请求的 CORS 预检。

## 会话与安全说明

后端保存的是 PBKDF2-HMAC-SHA256 密码摘要，不保存或记录明文密码。会话使用随机令牌，放在带有 `HttpOnly`、`SameSite=Lax` 和过期时间的 Cookie 中。会话保存在进程内存，服务重启后会失效。

本地 HTTP 演示默认不设置 `Secure` Cookie。通过 HTTPS 部署时设置 `SECURE_COOKIE=1`，让 Cookie 仅通过 HTTPS 发送。该演示账号、固定盐值和内存会话只适合本地练习，不适合真实用户系统。

## 验收与测试

在 `task02/` 目录运行以下命令。

```bash
python -m unittest discover -s tests -v
```

测试覆盖这些流程。

1. 使用 `test/123456` 登录，读取当前用户并打开受保护页面。
2. 使用错误密码登录，收到统一错误提示。
3. 未登录访问 `/app` 和 `/api/me`，分别被重定向或收到 `401`。
4. 退出登录后会话失效，受保护页面再次要求登录。
5. 空用户名或密码收到明确提示。
6. 前端默认来源的 CORS 预检通过，并允许携带会话 Cookie。

本机验证环境为 Python 3.13.14。一次实际运行产生以下输出。

```text
test_bad_credentials_use_same_message ... ok
test_empty_credentials_are_rejected ... ok
test_frontend_origin_preflight_is_allowed ... ok
test_login_success_reads_user_and_protected_page ... ok
test_logout_invalidates_session ... ok
test_unauthenticated_access_is_denied ... ok

Ran 6 tests in 3.228s

OK
```

完整运行命令和服务启动验证记录见 [验收记录](tests/验收记录.md)。
