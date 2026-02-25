# OpenClaw Evolve V2: 架构设计与工程规范 (GitOps-Driven Agent Evolution)

> **"不再扮演上帝，回归配置管理员。"**

## 1. 核心理念的崩塌与重建 (Paradigm Shift)

在 V1 版本中，系统试图扮演一个全知全能的“上帝”角色：它强行接管了容器的生命周期，通过读取不安全的本地 JSON 文件监控 Agent 状态，并在自认为合适的时候强杀旧容器、启动新容器。这种将**数据面 (Data Plane)** 与**控制面 (Control Plane)** 以及**编排系统 (Orchestration)** 混为一谈的设计，是引发系统脆弱性的根源。

V2 版本的核心定位倒转：**它不再是控制容器生死的“神”，而是一个依附于标准持续交付体系（GitOps）的“智能配置修改器（Configuration Mutator）”。**

### The GitOps Way
- **Agent 的进化，本质上是一次配置代码的反思与提交 (A self-reflective Git Commit)。**
- V2 系统只负责一件事：监控 Agent 的运行日志，提取失败经验，并转化为下一代 Agent 的 Prompt 补丁、技能 (Skills) 补丁或配置重载，最后将这些补丁作为一次标准的 Pull Request 或 Commit 提交到配置仓库。
- 至于“如何重启 Agent”的脏活，完全交给外部成熟的 CI/CD 流水线（如 GitHub Actions, ArgoCD, 或 K8s Operator）去执行。

---

## 2. 三层解耦架构 (Decoupled Architecture)

V2 架构将严格划分为三个物理上隔离的层级：

### 2.1 The Worker (数据面 - OpenClaw Agent 本体)
- **职责**：执行实际任务，产生副作用，并在遇到问题时报错。
- **约束**：
  - **绝对剥夺**其对 Docker Socket 和系统底层的控制权。
  - 所有状态、结果与报错，必须以结构化的 JSON 格式输出至统一日志中心或标准输出（stdout）。
  - 不再自己关心“我什么时候应该进化”。

### 2.2 The Mutator (控制面 - OpenClaw Evolve V2)
- **职责**：作为一个独立的无状态守护进程（Daemon）或定时任务（Cronjob）运行。
- **数据流转**：
  1. **摄取 (Ingest)**：抓取 Worker 的 Error Context 及运行轨迹。
  2. **反思 (Reflect)**：将上下文投递给 LLM 进行死因分析 (Root Cause Analysis)。
  3. **突变 (Mutate)**：基于反思结果，生成具有强契约（JSON Schema Validate）约束的配置补丁（包括新的 System Prompt、修复后的 Skill 代码、或者超参配置）。
  4. **提交 (Commit)**：将补丁转化为 Git Commit/PR 提交至 Agent 的配置仓库。
- **约束**：
  - 代码中绝对禁止包含 `docker restart` 或任何本地进程管理逻辑。**只改代码，不动机器。**

### 2.3 The Orchestrator (调度面 - 基础设施)
- **职责**：外部的标准基础设施（非本项目代码）。
- **流程**：监听 Git 仓库 Main/Prod 分支的变动。一旦发现 Mutator 提交了新的配置（新的 `generation`），自动触发 CD 流水线，优雅地滚动更新（Rolling Update）或重建 Worker 容器。

---

## 3. 软件工程规范红线 (Engineering Red Lines)

为了杜绝 V1 的业余实现，V2 必须遵守以下红线：

1. **废绝裸文件状态管理**：
   - 彻底禁止 `open('assets.json', 'w')`、`json.dump()` 这种缺乏并发锁机制的状态更新方式。
   - 所有跨代流转的业务状态（如经济账本、健康度历史、代次记录）必须打入 SQLite（单机标配部署）或 Redis/PostgreSQL（分布式部署），通过数据库事务（ACID）保证状态一致性。

2. **强制契约化配置 (Contract Driven)**：
   - LLM 吐出的“进化配置”是不可靠的。
   - 必须在 Mutator 和 Git 仓库之间设立强校验层（如 Pydantic 或 JSON Schema Validation）。
   - 任何破坏约定结构（如缺少必填字段、类型不匹配）的 LLM 响应，直接视为进化流产（Evolution Aborted），拒绝合入 Git。

3. **结构化“DNA”数据结构**：
   - 进化的产物不再是一堆打包的文件，而是精确的语义增量修改（Diffs）。

   *V2 进化补丁 Schema 示例*:
   ```json
   {
     "generation_id": "v2.1.0",
     "trigger_reason": "bankruptcy",
     "fatal_error_trace": "RateLimit hit on API X, missing backoff mechanism.",
     "root_cause_analysis": "Agent 缺乏对 429 状态码的感知，导致无限重试并耗尽生存资金。",
     "mutations": {
       "prompt_additions": [
         "Rule #42: When calling API X, you MUST check for HTTP 429 responses and wait 60 seconds before retrying."
       ],
       "config_overrides": {
         "MAX_RETRIES": 3,
         "RETRY_BACKOFF_BASE_SECONDS": 60
       },
       "new_skills": [
         {
           "name": "safe_api_caller",
           "description": "A robust wrapper for API calls implementing exponential backoff.",
           "filepath": "skills/safe_api.py",
           "code": "..." 
         }
       ]
     }
   }
   ```

---

## 4. V2 工程目录结构 (Standard Python Layout)

采用现代后端的标准模块化布局（Python 3.12+，基于 Poetry 或 uv）：

```text
evolve_engine_v2/
├── pyproject.toml              # 依赖管理 (使用 uv 或 poetry)
├── Makefile                    # lint, test, build 标准指令收口
├── run.py                      # 统一入口点
├── config/                     # Pydantic Settings 定义，不再去手工解析 .env
│   ├── __init__.py
│   └── settings.py
├── internal/                   # 核心业务逻辑 (外部不可见)
│   ├── analyzer/               # LLM反思引擎：对接错误日志，提取缺陷与根因
│   ├── mutator/                # 突变引擎：执行 Pydantic 强校验，生成新的 Config/Prompt
│   ├── gitops/                 # 发布引擎：封装对 Git/GitHub API 的操作 (PR/Commit)
│   └── store/                  # 持久层：SQLAlchemy/SQLModel 定义与数据库交互
├── pkg/                        # 可复用的基础支撑包 (内部无状态工具)
│   ├── logger/                 # 结构化日志引擎
│   ├── llm/                    # 封装着重试机制与降级策略的大模型客户端
│   └── telemetry/              # 暴露给 Prometheus 的基础运行指标
└── deployments/                # Dockerfile 和用于演示的 docker-compose.yml 
```

---

## 5. 开发实施路径 (Sprint Planning)

V2 的重构需要脚踏实地，分阶段进行：

### Sprint 1: 基础设施与数据模型 (The Foundation)
- [ ] 初始化 `pyproject.toml`，配置 `uv` 环境。
- [ ] 设立 `config` 模块，使用 Pydantic BaseSettings 统一接管所有系统环境变量。
- [ ] 设立 `internal/store` 模块，引入 SQLModel/SQLite，设计 `EvolutionRecord`、`AssetTransaction` 等数据库表结构，彻底替换旧版本的裸 JSON 写库。

### Sprint 2: 核心引擎反思与突变 (Analyzer & Mutator)
- [ ] 编写 `pkg/llm` 客户端。
- [ ] 编写 `internal/analyzer`，使其能够读取给定的 `error.log` 或上下文数组，调用 LLM 返回根因分析。
- [ ] **关键**：定义 `TargetMutation` 的 Pydantic 模型，编写 `internal/mutator` 确保 LLM 返回的内容能被 100% 结构化反序列化，拦截非法胡言乱语。

### Sprint 3: 形成 GitOps 闭环 (The Git Integration)
- [ ] 彻底移除旧版代码中的 `docker_spawner.py`。
- [ ] 开发 `internal/gitops` 模块，对接本地 Git 仓库或 GitHub API。
- [ ] 将合规的 `TargetMutation` 转换为对 Agent 目标仓库源文件（如 `system_prompt.md`, `config.yaml`）的具体修改，并提交。

---
> **"Ready for Code Review."**
