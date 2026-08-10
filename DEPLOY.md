# 博主管理系统 - 云端部署指南

## 系统信息
- **技术栈**：Python Flask + SQLAlchemy + PostgreSQL/SQLite + 原生 HTML/CSS/JS
- **本地默认账号**：admin / admin123
- **本地启动**：`python app.py` → 访问 http://localhost:5000

## 部署方式

### 方式一：Render（推荐，免费，自动部署）

#### 步骤 1：解压并推送代码到 GitHub

1. 解压 `blogger-management-deploy.zip`
2. 在 GitHub 创建新仓库（https://github.com/new），名称 `blogger-management`
3. 解压目录下打开终端/命令行，执行：
   ```bash
   cd 解压后的目录
   git init
   git add .
   git commit -m "Initial commit"
   git branch -M main
   git remote add origin https://github.com/你的用户名/blogger-management.git
   git push -u origin main
   ```
4. 推送时浏览器会弹出 GitHub 登录授权，按提示操作

#### 步骤 2：注册 Render 并部署

1. 打开 https://render.com，用 GitHub 账号一键登录
2. 登录后点 **Dashboard** → **New** → **Blueprint**
3. 选择 `blogger-management` 仓库 → 点 **Connect**
4. Render 会自动读取 `render.yaml`，显示将创建：
   - Web Service（运行 Flask 应用）
   - PostgreSQL 数据库（保存数据）
5. 点 **Apply** 等待部署（约 5-10 分钟）
6. 部署完成后，Render 会给你一个公网链接，类似：
   `https://blogger-management.onrender.com`

#### ⚠️ Render 免费层注意事项
- Web 服务 15 分钟无访问会休眠，下次访问需等待 30 秒唤醒
- 免费 PostgreSQL 数据库 90 天后过期，到期需手动续期或迁移
- 第一个月免费额度，后续需绑定信用卡（不超额不收费）

---

### 方式二：PythonAnywhere（无需 GitHub）

适合不想注册 GitHub 的用户，直接上传文件部署。

1. 打开 https://www.pythonanywhere.com 注册免费账号
2. 登录后点 **Web** → **Add a new web app**
3. 选择 **Flask** → 选择最新 Python 版本
4. 进入 **Files** 页面，把解压后的文件全部上传到 `/home/你的用户名/mysite/`（mysite 是默认项目目录）
5. 在 **Web** 页面点击 **Reload** 即可访问
6. 默认地址：`https://你的用户名.pythonanywhere.com`

#### ⚠️ PythonAnywhere 免费层限制
- 每天 CPU 时间有限（对小应用够用）
- 数据库：免费层 SQLite 可用，数据持久；推荐保留默认 SQLite 配置
- 不支持自定义域名
- 2 个并发请求上限

---

### 方式三：Railway（替代 Render）

如果 Render 注册有问题，可以用 Railway：

1. 打开 https://railway.app 用 GitHub 登录
2. 点 **New Project** → **Deploy from GitHub repo**
3. 选择 `blogger-management` 仓库
4. Railway 会自动检测 Python 项目并部署
5. 点 **Variables** 添加环境变量：`SECRET_KEY=任意字符串`
6. 点 **Settings** → **Networking** → **Generate Domain** 得到公网链接

#### Railway 注意事项
- 免费额度：每月 $5，超出按用量计费
- 需要绑定信用卡才能开通

---

## 部署后验证

部署成功后，访问公网链接应该能看到登录页：
- 用户名：`admin`
- 密码：`admin123`

登录后进入系统，所有模块（订单管理、博主库、领款池等）应该都正常显示。

如果遇到问题：
- **数据库连接错误**：检查环境变量 `DATABASE_URL` 是否正确配置
- **静态文件 404**：确保 `static/` 目录完整上传
- **502 Bad Gateway**：部署未完成，等待 1-2 分钟刷新
- **页面空白**：检查浏览器开发者工具（F12）→ Console 是否有 JS 错误

---

## 本地运行（如需）

如果部署后想继续本地开发：

```bash
cd 项目目录
python -m venv venv
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate

pip install -r requirements.txt
python app.py
```

访问 http://localhost:5000，默认账号 admin/admin123