# 智能聊天平台部署指南

## 前端部署 (Vercel)

### 1. 准备工作

确保你的项目已经推送到 GitHub、GitLab 或 Bitbucket。

### 2. Vercel 部署步骤

1. 访问 [Vercel](https://vercel.com) 并登录
2. 点击 "New Project"
3. 导入你的 Git 仓库
4. 配置环境变量：
   - `VITE_API_URL`: 后端 API 地址 (例如: `https://your-backend.railway.app`)
   - `VITE_WS_URL`: WebSocket 地址 (例如: `wss://your-backend.railway.app`)
   - `VITE_SUPABASE_URL`: Supabase 项目 URL
   - `VITE_SUPABASE_ANON_KEY`: Supabase 匿名密钥
5. 点击 "Deploy"

### 3. 自动部署配置

Vercel 会自动检测到这是一个 Vite 项目并使用正确的构建设置。`vercel.json` 文件已经配置好了：

- 构建命令: `npm run build`
- 输出目录: `dist`
- 框架: Vite
- SPA 路由支持
- CORS 头部配置

## 后端部署选项

由于 Vercel 不原生支持 FastAPI，我们需要将后端部署到其他平台。以下是推荐的选项：

### 选项 1: Railway (推荐)

**优势**: 简单易用，自动 HTTPS，良好的 Python 支持

#### 部署步骤:

1. 访问 [Railway](https://railway.app) 并登录
2. 点击 "New Project" → "Deploy from GitHub repo"
3. 选择你的仓库
4. Railway 会自动检测到 Python 项目
5. 配置环境变量：
   ```
   DATABASE_URL=postgresql://user:password@host:port/dbname
   REDIS_URL=redis://user:password@host:port
   JWT_SECRET_KEY=your-secret-key
   SUPABASE_URL=your-supabase-url
   SUPABASE_SERVICE_ROLE_KEY=your-service-role-key
   OPENAI_API_KEY=your-openai-key (可选)
   ```
6. 部署会自动开始

#### Railway 配置文件 (railway.toml):

```toml
[build]
builder = "NIXPACKS"

[deploy]
startCommand = "uvicorn app.main:app --host 0.0.0.0 --port $PORT"

[env]
PORT = "8000"
```

### 选项 2: Render

**优势**: 免费层可用，简单配置

#### 部署步骤:

1. 访问 [Render](https://render.com) 并登录
2. 点击 "New" → "Web Service"
3. 连接你的 Git 仓库
4. 配置设置：
   - **Name**: intelligent-chat-backend
   - **Environment**: Python 3
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
5. 添加环境变量（同 Railway）
6. 点击 "Create Web Service"

### 选项 3: DigitalOcean App Platform

**优势**: 可预测的定价，良好的性能

#### 部署步骤:

1. 访问 [DigitalOcean](https://cloud.digitalocean.com/apps) 并登录
2. 点击 "Create App"
3. 选择 GitHub 作为源
4. 选择你的仓库和分支
5. DigitalOcean 会自动检测到 Python 应用
6. 配置环境变量
7. 选择计划并部署

### 选项 4: 自托管 (Docker)

如果你有自己的服务器，可以使用 Docker 部署：

```bash
# 构建镜像
docker build -t intelligent-chat-backend .

# 运行容器
docker run -d \
  --name chat-backend \
  -p 8000:8000 \
  -e DATABASE_URL="your-database-url" \
  -e REDIS_URL="your-redis-url" \
  -e JWT_SECRET_KEY="your-secret-key" \
  intelligent-chat-backend
```

或使用 docker-compose：

```bash
docker-compose up -d
```

## 数据库设置

### Supabase (推荐)

1. 访问 [Supabase](https://supabase.com) 并创建新项目
2. 获取项目 URL 和 API 密钥
3. 运行数据库迁移：
   ```bash
   # 在后端项目目录中
   alembic upgrade head
   ```

### PostgreSQL (自托管)

如果使用自托管的 PostgreSQL：

```bash
# 创建数据库
createdb intelligent_chat

# 运行迁移
DATABASE_URL="postgresql://user:password@localhost/intelligent_chat" alembic upgrade head
```

## 环境变量配置

### 前端环境变量 (.env.local)

```env
VITE_API_URL=https://your-backend-url.com
VITE_WS_URL=wss://your-backend-url.com
VITE_SUPABASE_URL=https://your-project.supabase.co
VITE_SUPABASE_ANON_KEY=your-anon-key
```

### 后端环境变量

```env
# 数据库
DATABASE_URL=postgresql://user:password@host:port/dbname
REDIS_URL=redis://user:password@host:port

# 认证
JWT_SECRET_KEY=your-very-secure-secret-key
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Supabase
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_SERVICE_ROLE_KEY=your-service-role-key

# LLM (可选)
OPENAI_API_KEY=your-openai-api-key
ANTHROPIC_API_KEY=your-anthropic-api-key

# 应用设置
ENVIRONMENT=production
DEBUG=false
CORS_ORIGINS=["https://your-frontend-domain.vercel.app"]
```

## 部署后验证

### 1. 检查前端

- 访问你的 Vercel 域名
- 确保页面正常加载
- 检查浏览器控制台是否有错误

### 2. 检查后端

- 访问 `https://your-backend-url/docs` 查看 API 文档
- 测试健康检查端点: `https://your-backend-url/health`
- 检查数据库连接

### 3. 测试集成

- 尝试注册新用户
- 测试登录功能
- 创建聊天室并发送消息
- 验证实时消息功能

## 监控和日志

### 前端监控

- Vercel 提供内置的分析和错误跟踪
- 可以集成 Sentry 进行错误监控

### 后端监控

- 大多数平台提供内置日志
- 可以集成 Prometheus + Grafana 进行详细监控
- 使用 Sentry 进行错误跟踪

## 故障排除

### 常见问题

1. **CORS 错误**
   - 确保后端 CORS 设置包含前端域名
   - 检查 `vercel.json` 中的 headers 配置

2. **环境变量未生效**
   - 确保在部署平台正确设置了环境变量
   - 重新部署应用

3. **数据库连接失败**
   - 检查 DATABASE_URL 格式
   - 确保数据库服务正在运行
   - 验证网络连接和防火墙设置

4. **WebSocket 连接失败**
   - 确保后端支持 WebSocket
   - 检查 VITE_WS_URL 配置
   - 验证代理设置

### 调试技巧

1. 查看部署日志
2. 使用浏览器开发者工具检查网络请求
3. 检查后端日志中的错误信息
4. 使用 `curl` 测试 API 端点

## 扩展和优化

### 性能优化

1. **前端**:
   - 启用 Vercel 的边缘缓存
   - 使用代码分割
   - 优化图片和资源

2. **后端**:
   - 使用连接池
   - 实现缓存策略
   - 添加数据库索引
   - 使用 CDN 服务静态资源

### 扩展选项

1. **水平扩展**: 增加更多后端实例
2. **数据库扩展**: 使用读写分离
3. **缓存层**: Redis 集群
4. **负载均衡**: 使用 Nginx 或云负载均衡器

---

**注意**: 这个部署指南涵盖了基本的部署流程。根据你的具体需求，可能需要调整配置和设置。建议在生产环境中实施适当的安全措施、备份策略和监控系统。