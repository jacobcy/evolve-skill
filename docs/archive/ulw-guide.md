# OhMyOpenCode UltraWork (ulw) 完全指南

> **魔法词**: 在任意 prompt 中包含 `ultrawork` 或 `ulw`，自动激活所有高级功能

---

## 🎯 快速开始

### 基础用法
```
帮我重构这个代码库 ulw
```
```
ulw 帮我写一个 Python 爬虫
```
```
分析这个项目并生成文档 ultrawork
```

### 进阶模式
```
ulw --mode=deep 深入分析代码架构
ulw --parallel 并行执行多个任务
ulw --background 后台持续运行
```

---

## 🤖 核心 Agents (智能体)

### 1. Sisyphus -  relentless 执行者
**模型**: `anthropic/claude-opus-4-5` (variant: max)

**用途**: 复杂任务分解和持续执行
- 自动将大任务拆分为子任务
- 持续执行直到完成
- 处理错误和重试逻辑

**使用场景**:
```
ulw 帮我重构整个项目结构，使用 Sisyphus 模式
```

### 2. Oracle - 智能问答
**模型**: `google/antigravity-gemini-3-pro` (variant: high)

**用途**: 代码分析、架构建议、最佳实践
- 深度代码审查
- 架构设计建议
- 技术选型咨询

**使用场景**:
```
ulw Oracle 分析这个设计模式是否合理
```

### 3. Explore - 快速探索
**模型**: `anthropic/claude-haiku-4-5`

**用途**: 代码库快速探索
- 快速了解项目结构
- 查找特定功能实现
- 生成代码地图

**使用场景**:
```
ulw explore 这个项目的主要模块有哪些
```

### 4. Librarian - 文档管理
**模型**: `anthropic/claude-sonnet-4-5`

**用途**: 文档生成和维护
- 自动生成 README
- 代码注释补全
- API 文档生成

**使用场景**:
```
ulw librarian 为这个项目生成完整文档
```

### 5. Multimodal-Looker - 多模态分析
**模型**: `google/antigravity-gemini-3-flash`

**用途**: 图像、PDF 等多模态内容处理
- 分析 UI 截图
- 处理技术文档 PDF
- 图表理解和转换

**使用场景**:
```
ulw 分析这个设计稿并生成对应的 CSS 代码
```

### 6. Prometheus - 计划制定者
**模型**: `anthropic/claude-opus-4-5` (variant: max)

**用途**: 任务规划和分解
- 通过对话制定详细计划
- 生成可执行的任务清单
- 风险评估和预案

**激活方式**: 按 **Tab** 键进入 Prometheus 模式

**使用场景**:
```
# 按 Tab 进入 Prometheus 模式
> 我想开发一个电商网站
# Prometheus 会通过提问完善计划
# 完成后运行
/start-work
```

### 7. Metis - 策略顾问
**模型**: `anthropic/claude-opus-4-5` (variant: max)

**用途**: 策略性思考和决策
- 技术路线规划
- 风险评估
- 权衡分析

**使用场景**:
```
ulw metis 分析采用微服务架构的利弊
```

### 8. Momus - 代码审查
**模型**: `anthropic/claude-opus-4-5` (variant: max)

**用途**: 严格的代码审查
- 潜在 bug 检测
- 性能问题识别
- 安全漏洞扫描

**使用场景**:
```
ulw momus 审查这段代码的质量
```

### 9. Atlas - 架构师
**模型**: `anthropic/claude-sonnet-4-5`

**用途**: 系统架构设计
- 高-level 架构设计
- 组件关系图
- 扩展性规划

**使用场景**:
```
ulw atlas 设计一个高并发的消息系统架构
```

---

## 📂 任务类别 (Categories)

自动根据任务类型选择最佳模型：

| 类别 | 模型 | 用途 |
|------|------|------|
| **visual-engineering** | `google/antigravity-gemini-3-pro` | UI/视觉相关任务 |
| **ultrabrain** | `google/antigravity-gemini-3-pro` (high) | 深度思考任务 |
| **artistry** | `google/antigravity-gemini-3-pro` (high) | 创意设计任务 |
| **quick** | `anthropic/claude-haiku-4-5` | 快速简单任务 |
| **unspecified-low** | `anthropic/claude-sonnet-4-5` | 中等复杂度 |
| **unspecified-high** | `anthropic/claude-sonnet-4-5` | 高复杂度 |
| **writing** | `google/antigravity-gemini-3-flash` | 文档写作任务 |

**使用方式**:
```
ulw --category=visual-engineering 设计这个界面
ulw --category=ultrabrain 解决这个算法问题
```

---

## 🛠️ Skills (技能)

oh-my-opencode 内置多种技能，通过 `/skill` 命令调用：

### 常用 Skills

```bash
# 查看可用 skills
opencode skills list

# 使用特定 skill
/skill <skill-name>
```

### 自定义 Skill

创建 `.opencode/skills/my-skill.md`:

```markdown
# My Custom Skill

## Description
描述这个技能的作用

## When to Use
- 适用场景1
- 适用场景2

## Instructions
具体的执行指令...

## Examples
示例1: ...
示例2: ...
```

---

## 🔄 Subagents (子代理)

并行执行任务的关键特性：

### 1. 自动并行化
当使用 `ulw` 时，复杂任务自动分解为子任务并行执行

### 2. 手动创建 Subagent
```bash
# 创建专门的子代理
@subagent --name="frontend-expert" --model="anthropic/claude-sonnet-4-5"

# 分配任务给子代理
@frontend-expert 优化这个 React 组件的性能
```

### 3. 多代理协作
```
ulw 并行执行：
1. @backend-dev 设计数据库 schema
2. @frontend-dev 设计 API 接口
3. @devops 准备部署配置
```

### 4. Subagent 生命周期
- **创建**: `@subagent --name="name"`
- **使用**: `@name 任务描述`
- **销毁**: `@subagent --destroy name`

---

## 🪝 Hooks (钩子)

在特定事件点执行自定义逻辑：

### 可用 Hooks

| Hook | 触发时机 |
|------|----------|
| `before-task` | 任务开始前 |
| `after-task` | 任务完成后 |
| `on-error` | 发生错误时 |
| `before-commit` | 提交代码前 |
| `after-commit` | 提交代码后 |

### 配置 Hooks

在 `~/.config/opencode/opencode.json`:

```json
{
  "hooks": {
    "before-task": [
      "echo 'Task starting...'",
      "./scripts/pre-check.sh"
    ],
    "after-task": [
      "echo 'Task completed!'"
    ]
  }
}
```

---

## 🔌 MCP (Model Context Protocol)

扩展 OpenCode 能力的协议：

### 内置 MCPs
- **filesystem**: 文件系统操作
- **git**: Git 操作增强
- **github**: GitHub API 集成

### 使用 MCP
```bash
# 列出可用 MCPs
opencode mcp list

# 启用 MCP
opencode mcp enable <mcp-name>

# 在 ulw 中使用 MCP
ulw 使用 github mcp 创建一个新的 PR
```

### 自定义 MCP Server

创建 `mcp-server.js`:

```javascript
const { Server } = require('@opencode/mcp');

const server = new Server({
  name: 'my-mcp',
  version: '1.0.0'
});

server.tool('my-tool', {
  description: 'My custom tool',
  parameters: {
    input: { type: 'string' }
  }
}, async ({ input }) => {
  return { result: `Processed: ${input}` };
});

server.start();
```

---

## 🎮 高级技巧

### 1. 背景任务
```
ulw --background 持续监控这个目录的变更
```

### 2. 条件执行
```
ulw 如果测试通过就部署，否则回滚
```

### 3. 迭代优化
```
ulw 迭代优化这个函数直到性能提升 50%
```

### 4. 跨文件重构
```
ulw 将所有 console.log 替换为 logger.info
```

### 5. 智能测试
```
ulw 为这个模块生成单元测试并运行，确保覆盖率 >80%
```

### 6. 代码迁移
```
ulw 将 Python 2 代码迁移到 Python 3
```

### 7. 文档同步
```
ulw 确保代码注释与实现保持同步
```

---

## 📝 最佳实践

### 1. 清晰的指令
```
# ✅ 好
ulw 分析 src/ 目录，找出所有未使用的导入并删除

# ❌ 不好
ulw 优化代码
```

### 2. 指定范围
```
ulw --scope=src/components 重构所有组件
```

### 3. 结果验证
```
ulw 重构后运行测试确保没有破坏功能
```

### 4. 渐进式交付
```
ulw 分 3 个步骤完成：1.分析 2.重构 3.测试
```

---

## 🚀 快捷命令

| 命令 | 作用 |
|------|------|
| `opencode` | 启动交互式会话 |
| `opencode .` | 分析当前目录 |
| `opencode <file>` | 分析特定文件 |
| `opencode auth login` | 认证 |
| `opencode auth logout` | 登出 |
| `/start-work` | 执行 Prometheus 计划 |
| `/stop` | 停止当前任务 |
| `/status` | 查看任务状态 |

---

## 💡 示例场景

### 场景 1: 新项目初始化
```
ulw 帮我初始化一个 TypeScript + React 项目，包含：
- ESLint + Prettier 配置
- Jest 测试框架
- GitHub Actions CI/CD
- 自动生成 CHANGELOG
```

### 场景 2: 代码审查
```
ulw momus 全面审查 src/ 目录代码，关注：
- 潜在的安全漏洞
- 性能瓶颈
- 代码异味
- 生成审查报告
```

### 场景 3: 功能开发
```
ulw 实现用户认证系统，包含：
1. @backend-dev: 设计 API 和数据库
2. @frontend-dev: 实现登录页面
3. @devops: 配置 JWT 密钥
```

### 场景 4: 文档生成
```
ulw librarian 为整个代码库生成：
- API 文档
- 架构图
- 贡献指南
- 部署文档
```

---

## 📚 参考链接

- [OhMyOpenCode GitHub](https://github.com/code-yeongyu/oh-my-opencode)
- [OpenCode 文档](https://opencode.ai/docs)
- [Antigravity Auth](https://github.com/NoeFabris/opencode-antigravity-auth)

---

**记住**: `ulw` 是你的超能力，只需包含这个词，其他交给 agents！
