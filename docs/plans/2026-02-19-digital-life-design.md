# Digital Life System - Design Document

> **项目定位**: 实验性数字生命系统，观察 Agent 在隔离环境中的自由演化
>
> **设计原则**: Agent-First Architecture - 代码负责机械迁移和经济基础设施，Agent 负责认知学习和决策

---

## 1. 项目目标

打造一个能自我进化的"数字生命"实验：
- Agent 有自己的隔离空间，可以自由探索
- 有经济激励系统，需要赚钱支付生存成本
- 可以消费（API调用、投资等），有真实的资源压力
- 代际传承记忆和资产，累积智慧
- 通过监控面板观察演化过程

---

## 2. 系统架构

```
┌────────────────────────────────────────────────────────────────┐
│                    Digital Life System                          │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │                    main.py (入口)                         │  │
│  │  - 初始化所有组件                                          │  │
│  │  - 启动主循环                                              │  │
│  └──────────────────────────────────────────────────────────┘  │
│                              │                                  │
│         ┌────────────────────┼────────────────────┐            │
│         ↓                    ↓                    ↓            │
│  ┌─────────────┐      ┌─────────────┐      ┌─────────────┐    │
│  │  经济引擎    │      │  健康监测    │      │  进化管理    │    │
│  │  Economy    │      │  Health     │      │  Evolution  │    │
│  │  Engine     │      │  Monitor    │      │  Manager    │    │
│  └─────────────┘      └─────────────┘      └─────────────┘    │
│         │                    │                    │            │
│         └────────────────────┼────────────────────┘            │
│                              ↓                                  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │                   共享数据层 (shared/)                     │  │
│  │  - assets.json      (资产负债表)                          │  │
│  │  - memory/          (日记/观察记录)                       │  │
│  │  - ancestry.json    (家族谱系)                            │  │
│  │  - health_state.json(健康状态快照)                        │  │
│  │  - anchor_genes.json(核心使命 - 不可变)                   │  │
│  └──────────────────────────────────────────────────────────┘  │
│                              │                                  │
│                              ↓                                  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │                   监控面板 (dashboard/)                    │  │
│  │  - FastAPI 后端                                           │  │
│  │  - Web UI (实时状态/资产曲线/活动流/家族树)                 │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                 │
└────────────────────────────────────────────────────────────────┘
```

---

## 3. 核心模块设计

### 3.1 经济引擎 (`core/economy_engine.py`)

**职责**: 管理数字生命的资产和消费

```
assets.json 结构:
{
  "balance": 100.00,           // 当前余额
  "initial_grant": 100.00,     // 初始资金
  "survival_cost_per_hour": 0.50,  // 每小时生存成本
  "earnings": [                // 收入记录
    {"timestamp": "...", "source": "content_creation", "amount": 5.00, "desc": "写了篇分析"},
    {"timestamp": "...", "source": "investment", "amount": 2.30, "desc": "投资收益"}
  ],
  "expenses": [                // 支出记录
    {"timestamp": "...", "type": "survival", "amount": 0.50},
    {"timestamp": "...", "type": "api_call", "amount": 0.10, "service": "claude"}
  ],
  "investments": [             // 投资组合（可选）
    {"id": "...", "amount": 10.00, "type": "..."}
  ]
}
```

**核心方法**:
- `charge_survival_cost()` - 每小时自动扣费
- `record_earning(source, amount, desc)` - 记录收入
- `record_expense(type, amount, **kwargs)` - 记录支出
- `check_bankruptcy()` - 检测是否破产
- `transfer_to_next_generation()` - 资产传承给下一代

**收入来源**:
1. **创造价值** - Agent 产出内容（文章、分析、工具），人类评估后给予奖励
2. **投资收益** - Agent 可投资（真实的或模拟的），盈亏自负

**支出**:
1. **生存成本** - 每小时固定扣除
2. **API 调用** - 使用 Claude 等服务的费用
3. **消费** - Agent 主观的消费行为

### 3.2 健康监测 (`core/health_monitor.py`)

**职责**: 追踪 Agent 的活跃度和学习进度，检测"卡顿"

```
health_state.json 结构:
{
  "generation": 1,
  "start_time": "2026-02-19T10:00:00",
  "last_activity": "2026-02-19T15:30:00",
  "activity_log": [
    {"timestamp": "...", "type": "exploration", "desc": "阅读了3篇文档"},
    {"timestamp": "...", "type": "creation", "desc": "写了一篇分析"},
    {"timestamp": "...", "type": "learning", "desc": "学习了新概念"}
  ],
  "metrics": {
    "total_activities": 45,
    "exploration_count": 20,
    "creation_count": 15,
    "learning_count": 10,
    "idle_hours": 2.5
  },
  "health_score": 0.85,        // 0-1, 综合健康度
  "status": "healthy"          // healthy / declining / stuck / critical
}
```

**健康评估逻辑**:
- **活跃度**: 最近 24h 内的活动数量
- **学习进度**: 新知识/技能的获取
- **卡顿检测**: 连续 N 小时无活动 → 标记为 "stuck"
- **健康分数**: 综合各项指标计算 0-1 分数

**进化触发条件**:
1. 时间到期（7天）→ 正常进化
2. 健康状态 "stuck" 超过 24h → 提前进化
3. 破产超过 24h → 提前进化（失败标记）

### 3.3 进化管理 (现有 `core/handover_manager.py` 扩展)

**新增传承内容**:
- `assets.json` → 资产负债表完整传承
- `memory/` → 日记、观察记录、学到的知识

**进化流程扩展**:
1. 健康监测判断是否需要进化
2. 经济引擎结算当前资产
3. 打包 DNA（现有逻辑）+ 资产表 + 记忆库
4. 生成进化笔记（包含经济教训）
5. 启动下一代容器
6. 生存电路验证（现有逻辑）

### 3.4 Agent 接口 (`core/agent_interface.py`)

**职责**: 定义 Agent 与系统的交互协议

**Agent 可调用的方法**:
```python
class AgentInterface:
    # 经济相关
    def get_balance() -> float
    def record_creation(title: str, content: str) -> dict  # 提交创作
    def make_investment(type: str, amount: float) -> dict
    def log_expense(type: str, amount: float, desc: str)

    # 健康相关
    def log_activity(type: str, desc: str)  # 记录活动
    def get_health_status() -> dict

    # 记忆相关
    def write_journal(entry: str)  # 写日记
    def save_observation(topic: str, content: str)  # 保存观察
    def recall_memories(query: str) -> list  # 回忆
```

### 3.5 监控面板 (`dashboard/`)

**技术栈**: FastAPI + 简单 HTML/JS（或 Streamlit）

**功能**:
- 实时状态卡片（当前代数、存活时间、余额、健康分数）
- 资产曲线图（余额随时间变化）
- 活动流（最近的探索、创作、学习）
- 家族树（ancestry.json 可视化）
- 进化历史（每代的进化笔记）

**API 端点**:
```
GET /api/status          # 获取当前状态
GET /api/assets          # 获取资产详情
GET /api/health          # 获取健康状态
GET /api/activities      # 获取活动流
GET /api/ancestry        # 获取家族谱系
GET /api/evolution-notes # 获取进化笔记
```

---

## 4. 数据目录结构

```
shared/
├── assets.json           # 资产负债表
├── health_state.json     # 健康状态
├── ancestry.json         # 家族谱系（已有）
├── anchor_genes.json     # 核心使命（已有）
└── memory/               # 记忆库
    ├── journal/          # 日记（按代组织）
    │   ├── gen1.md
    │   ├── gen2.md
    │   └── ...
    ├── observations/     # 观察记录
    │   └── ...
    └── lessons/          # 学到的教训
        └── ...
```

---

## 5. 生命周期时序图

```
时间线: ──────────────────────────────────────────────────────►

[Gen 1 启动]
    │
    ├─ 初始化: 100 代币初始资金
    │
    ├─ 每 1 小时: 扣除生存成本 0.5
    │
    ├─ Agent 自主活动:
    │   ├─ 探索数据 → log_activity("exploration", ...)
    │   ├─ 创作内容 → record_creation(...)
    │   ├─ 投资决策 → make_investment(...)
    │   └─ 写日记 → write_journal(...)
    │
    ├─ 健康监测 (持续):
    │   ├─ 活跃度 OK → 继续
    │   ├─ 卡住 24h → 触发进化
    │   └─ 破产 24h → 触发进化(失败)
    │
    ├─ [7天或提前触发]
    │
    ├─ 进化准备:
    │   ├─ 结算资产
    │   ├─ 打包记忆
    │   └─ 生成进化笔记
    │
    ├─ [Gen 2 启动]
    │   ├─ 继承资产
    │   ├─ 继承记忆
    │   └─ 阅读进化笔记
    │
    └─ Gen 1 退出
```

---

## 6. 文件修改清单

### 新增文件
| 文件 | 说明 |
|------|------|
| `core/economy_engine.py` | 经济引擎 |
| `core/health_monitor.py` | 健康监测 |
| `core/agent_interface.py` | Agent 接口 |
| `dashboard/main.py` | 监控面板后端 |
| `dashboard/templates/index.html` | 监控面板前端 |
| `shared/assets.json` | 资产表（首次运行创建） |
| `shared/health_state.json` | 健康状态（首次运行创建） |
| `shared/memory/` | 记忆库目录 |

### 修改文件
| 文件 | 修改内容 |
|------|----------|
| `main.py` | 集成经济引擎和健康监测 |
| `core/handover_manager.py` | 扩展传承逻辑（资产+记忆） |
| `core/genetic_extractor.py` | 打包记忆库到 DNA |
| `bootstrapper/bootstrapper.py` | 初始化资产和健康状态 |

### 需修复的现有 Bug（来自 question-1.md）
| 优先级 | 文件 | 问题 |
|--------|------|------|
| P0 | `handover_manager.py:42` | `project_dir` → `self.project_dir` |
| P0 | `bootstrapper.py` | 缺少 `import time` |
| P1 | `trigger_monitor.py` | 状态持久化到文件 |
| P1 | `docker_spawner.py` | 容器名称冲突处理 |

---

## 7. 实施路径

### Phase 1: 基础修复 (1-2天)
- 修复 P0/P1 级别的 bug
- 添加状态持久化
- 完善错误处理

### Phase 2: 经济系统 (2-3天)
- 实现 `economy_engine.py`
- 实现资产传承
- 集成到主循环

### Phase 3: 健康监测 (1-2天)
- 实现 `health_monitor.py`
- 实现卡顿检测
- 集成到进化触发逻辑

### Phase 4: Agent 接口 (1天)
- 实现 `agent_interface.py`
- 编写 Agent 可用的工具函数

### Phase 5: 监控面板 (2-3天)
- FastAPI 后端
- 简单 Web UI
- 实时数据展示

### Phase 6: 测试与调优 (持续)
- 端到端测试
- 参数调优（生存成本、健康阈值等）
- 观察第一代数字生命的行为

---

## 8. 待讨论/决策

- [ ] 初始资金和生存成本的具体数值
- [ ] "创造价值"的评估和奖励机制
- [ ] 投资功能是否需要真实 API 还是模拟
- [ ] 监控面板是否需要认证
- [ ] Agent 的 system prompt 如何设计

---

## 附录: Agent-First 设计原则

### 由代码保证的 (Mechanical)
- ✅ DNA 打包和传递
- ✅ 容器生命周期管理
- ✅ 状态持久化
- ✅ 经济结算（资产加减）
- ✅ 健康指标计算
- ✅ 监控面板数据

### 由 Agent 决定的 (Cognitive)
- 📖 如何赚钱（创作什么、投资什么）
- 🧠 如何消费（花在哪里）
- 📝 写什么日记
- 🎯 设置什么目标
- 🔍 探索什么领域
- 💡 从进化笔记中学到什么
