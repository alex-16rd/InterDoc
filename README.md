# 智能聊天平台 (InterDocs Chat Platform)

一个基于 FastAPI + React + WebSocket 的现代化智能聊天平台，支持多租户、实时消息、AI 对话等功能。

## 🚀 功能特性

### 核心功能
- **多租户系统**：支持多个组织独立使用
- **用户认证**：JWT 认证，角色权限管理
- **实时聊天**：WebSocket 实时消息推送
- **聊天室管理**：创建、加入、管理聊天室
- **智能对话**：集成 LLM API（OpenAI、Claude、Gemini）
- **文件分享**：支持文件上传和分享
- **消息搜索**：全文搜索历史消息

### 技术特性
- **高性能**：异步处理，支持高并发
- **可扩展**：微服务架构，易于扩展
- **安全性**：数据加密，权限控制
- **监控**：Prometheus + Grafana 监控
- **容器化**：Docker 部署，易于运维

## 🏗️ 技术架构

### 后端技术栈
- **FastAPI**：现代化 Python Web 框架
- **SQLAlchemy**：ORM 数据库操作
- **PostgreSQL**：主数据库
- **Redis**：缓存和会话存储
- **WebSocket**：实时通信
- **JWT**：身份认证
- **Pydantic**：数据验证

### 前端技术栈
- **React 18**：用户界面框架
- **TypeScript**：类型安全
- **Vite**：构建工具
- **Tailwind CSS**：样式框架
- **Zustand**：状态管理
- **React Router**：路由管理
- **Axios**：HTTP 客户端

### 基础设施
- **Docker**：容器化部署
- **Nginx**：反向代理和负载均衡
- **Prometheus**：监控指标收集
- **Grafana**：监控数据可视化

## 📦 项目结构

```
InterDocs/
├── api/                    # 后端 API 服务
│   ├── models/            # 数据库模型
│   ├── routes/            # API 路由
│   ├── schemas/           # Pydantic 模式
│   ├── utils/             # 工具函数
│   ├── websocket.py       # WebSocket 处理
│   └── main.py            # 应用入口
├── src/                   # 前端源码
│   ├── components/        # React 组件
│   ├── pages/             # 页面组件
│   ├── hooks/             # 自定义 Hooks
│   ├── utils/             # 工具函数
│   └── types/             # TypeScript 类型
├── supabase/              # 数据库迁移
│   └── migrations/        # SQL 迁移文件
├── docker-compose.yml     # Docker 编排
├── Dockerfile             # 后端镜像
├── Dockerfile.frontend    # 前端镜像
└── nginx.conf             # Nginx 配置
```

## 🚀 快速开始

### 环境要求
- Docker & Docker Compose
- Node.js 18+ (开发环境)
- Python 3.11+ (开发环境)

### 1. 克隆项目
```bash
git clone <repository-url>
cd InterDocs
```

### 2. 环境配置
```bash
# 复制环境变量模板
cp .env.example .env

# 编辑环境变量
# 配置数据库、Redis、JWT 密钥等
```

### 3. Docker 部署（推荐）
```bash
# 构建并启动所有服务
docker-compose up -d

# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f
```

### 4. 访问应用
- **前端应用**：http://localhost
- **API 文档**：http://localhost/api/docs
- **Grafana 监控**：http://localhost:3001 (admin/admin)
- **Prometheus**：http://localhost:9090

## 🛠️ 开发环境

### 后端开发
```bash
# 进入后端目录
cd api

# 安装依赖
pip install -r requirements.txt

# 启动开发服务器
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 前端开发
```bash
# 安装依赖
npm install

# 启动开发服务器
npm run dev

# 构建生产版本
npm run build

# 代码检查
npm run lint
npm run type-check
```

## 📊 API 文档

### 认证接口
- `POST /api/v1/auth/register` - 用户注册
- `POST /api/v1/auth/login` - 用户登录
- `POST /api/v1/auth/refresh` - 刷新令牌
- `POST /api/v1/auth/logout` - 用户登出

### 用户管理
- `GET /api/v1/users/me` - 获取当前用户信息
- `PUT /api/v1/users/me` - 更新用户信息
- `GET /api/v1/users` - 获取用户列表（管理员）

### 聊天室管理
- `GET /api/v1/rooms` - 获取聊天室列表
- `POST /api/v1/rooms` - 创建聊天室
- `GET /api/v1/rooms/{room_id}` - 获取聊天室详情
- `PUT /api/v1/rooms/{room_id}` - 更新聊天室
- `POST /api/v1/rooms/{room_id}/join` - 加入聊天室

### 消息管理
- `GET /api/v1/messages/room/{room_id}` - 获取房间消息
- `POST /api/v1/messages/room/{room_id}` - 发送消息
- `PUT /api/v1/messages/{message_id}` - 编辑消息
- `DELETE /api/v1/messages/{message_id}` - 删除消息

### WebSocket 连接
- `WS /api/v1/ws/chat` - WebSocket 聊天连接

## 🔧 配置说明

### 环境变量

#### 应用配置
```env
APP_NAME=InterDocs Chat Platform
APP_VERSION=1.0.0
ENVIRONMENT=development
DEBUG=true
```

#### 数据库配置
```env
DATABASE_URL=postgresql://user:password@localhost:5432/interdocs
REDIS_URL=redis://localhost:6379/0
```

#### JWT 配置
```env
JWT_SECRET_KEY=your-secret-key
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30
```

#### LLM API 配置
```env
OPENAI_API_KEY=your-openai-key
ANTHROPIC_API_KEY=your-claude-key
GOOGLE_API_KEY=your-gemini-key
```

## 🧪 测试

### 后端测试
```bash
# 运行单元测试
pytest

# 运行测试并生成覆盖率报告
pytest --cov=api

# 运行特定测试
pytest tests/test_auth.py
```

### 前端测试
```bash
# 运行单元测试
npm test

# 运行 E2E 测试
npm run test:e2e
```

## 📈 监控和日志

### Prometheus 指标
- HTTP 请求指标
- WebSocket 连接数
- 数据库连接池状态
- 应用性能指标

### Grafana 仪表板
- 系统概览
- API 性能监控
- 用户活跃度
- 错误率统计

### 日志管理
- 结构化日志输出
- 日志级别控制
- 错误追踪
- 审计日志

## 🔒 安全性

### 认证和授权
- JWT 令牌认证
- 角色基础访问控制（RBAC）
- 多租户数据隔离
- API 限流保护

### 数据安全
- 密码哈希存储
- 敏感数据加密
- SQL 注入防护
- XSS 攻击防护

## 🚀 部署指南

### 生产环境部署

1. **服务器准备**
   ```bash
   # 安装 Docker
   curl -fsSL https://get.docker.com -o get-docker.sh
   sh get-docker.sh
   
   # 安装 Docker Compose
   sudo curl -L "https://github.com/docker/compose/releases/download/v2.20.0/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
   sudo chmod +x /usr/local/bin/docker-compose
   ```

2. **环境配置**
   ```bash
   # 设置生产环境变量
   export ENVIRONMENT=production
   export DEBUG=false
   
   # 配置数据库和 Redis
   # 设置强密码和安全配置
   ```

3. **SSL 证书**
   ```bash
   # 使用 Let's Encrypt
   sudo apt install certbot
   sudo certbot certonly --standalone -d your-domain.com
   ```

4. **启动服务**
   ```bash
   docker-compose -f docker-compose.prod.yml up -d
   ```

### 扩展部署
- 使用 Kubernetes 进行容器编排
- 配置负载均衡器
- 设置数据库主从复制
- 配置 CDN 加速

## 🤝 贡献指南

### 开发流程
1. Fork 项目
2. 创建功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 创建 Pull Request

### 代码规范
- 遵循 PEP 8 (Python) 和 ESLint (JavaScript/TypeScript)
- 编写单元测试
- 更新文档
- 提交信息使用约定式提交格式

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 📞 支持

如果您遇到问题或有建议，请：

1. 查看 [FAQ](docs/FAQ.md)
2. 搜索现有的 [Issues](https://github.com/your-repo/issues)
3. 创建新的 Issue
4. 联系维护团队

## 🙏 致谢

感谢所有为这个项目做出贡献的开发者和社区成员。

---

**InterDocs Chat Platform** - 让沟通更智能，让协作更高效！