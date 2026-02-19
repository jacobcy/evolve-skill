# OpenClaw Evolutionary Skill (evolve_skill)

> **"不破不立，败中求生。"**

`evolve_skill` 是 OpenClaw Agent 的核心生命周期管理模块。它打破了 Agent 长期运行导致的“状态腐败”与“认知停滞”，通过**代际更替**与**遗传加速**，实现 Agent 的持续优化与进化。

## 🪐 核心理念 (Philosophy)

- **代际更替**: 定期重构运行环境，保持系统纯净度，消除长期运行带来的冗余和噪声。
- **生存压力**: 将失败视为进化的唯一动力。通过提取错误日志进行分析，并在下一代中实现“突变”修正。
- **DNA 传承**: 遵循 RWP (Role-Workflow-Project) 架构，确保核心配置（DNA）跨代增长，而任务执行（Project）保持连续。

## 🛠️ 功能模块 (Technical Specs)

- **遗传提取 (DNA Packing)**: 自动压缩 `./config`, `./custom_skills` 与 `.env`。
- **演化笔记 (Evolution Notes)**: 调用 LLM 分析 `error.log`，生成针对下一代的避坑指南与策略调整。
- **实例克隆 (Docker Spawn)**: 访问宿主机 Docker Socket，派生 v{n+1} 实例。
- **优雅交替 (Handover)**: 子代 READY 信号回传后，父代安全退出并清理自身。

## 🚀 快速开始 (Quick Start)

### 1. 环境准备
确保你的 OpenClaw 容器挂载了 Docker Socket：
```yaml
services:
  openclaw:
    image: openclaw:latest
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock
      - ./project:/app/project
```

### 2. 触发逻辑
技能会自动运行并监测以下条件：
- **时间限制**: 运行达 7 天自动触发进化。
- **失败阈值**: 累计报错达 10 次自动触发进化。

python3 main.py --force
```

### 4. 基因初始化 (Initial Seeding)
首次运行前，请确保 `/app/project/shared/anchor_genes.json` 已存在。这是你的“真理锚点”，定义了 Agent 的原生使命：
```json
{
    "mission_statement": "你的核心使命描述...",
    "core_constraints": ["约束1", "约束2"],
    "primary_directives": ["指令1"]
}
```
如果没有该文件，系统将按默认模板自动创建。

## 📂 目录结构

```text
evolve_skill/
├── core/                    # 核心逻辑模块
│   ├── genetic_extractor.py  # 遗传物质提取器
│   ├── docker_spawner.py    # Docker 实例分化器
│   ├── trigger_monitor.py   # 触发机制监视器
│   └── handover_manager.py  # 代际交替管理器
├── templates/               # 模板文件
│   └── evolution_notes_template.md
├── bootstrapper/            # 新实例引导程序
│   └── bootstrapper.py
├── shared/                  # 共享数据
│   └── ancestry.json        # 族谱日志
├── main.py                  # 主入口
└── SKILL.md                 # 技能文档
```

## 🛡️ 安全与性能
- **DNA 加密**: 敏感 `.env` 文件仅在受信任的本地挂载卷中传输。
- **轻量化**: 演化过程中的 CPU 占用率严格限制在 20% 以内。
- **原子性**: 确保子代完全启动并报告 READY 后才销毁父代，防止服务中断。

## 🛡️ 数字免疫系统 (Digital Immune System)
针对幻觉、目录混乱和系统崩溃，我们建立了多重防护：
- **真理锚点 (Truth Anchor)**: 通过 `anchor_genes.json` 定义不可篡改的使命与约束，防止演化中的认知偏差。
- **完整性校验 (Integrity Checker)**: 演化前的自检程序，确保核心目录（core, bootstrapper, shared）完整且无递归结构。
- **生存电路 (Survival Circuit)**: 5 分钟健康观察窗口。子代必须持续发送心跳，否则父代将拒绝退出并触发保护性回退。

## 🔍 基因搜寻与拾荒 (Fuzzy Gene Scavenging)
即使父代环境混乱，`evolve_skill` 也能找回失落的资产：
- **全域搜寻**: `core/gene_scout.py` 会自动扫描工作区，识别散落在各处的 `role_*.md`, `*_skill.py`, `WORKFLOW.md` 等。
- **自动归位**: 搜寻到的“野生基因”将被打包入 DNA 的 `scavenged/` 目录，并建议在下一代中归口管理。
- **RWP 对齐**: 即使目录结构不标准，系统也会根据文件名和内容特征将其映射回 Role-Workflow-Project 的标准层级。

## 🧬 方法论遗传 (Methodological Inheritance)
本技能不仅仅传递配置，更传递**工作经验**：
- **历史回溯**: 自动保留 `task.md` 和 `walkthrough.md` 至下一代的 `history/` 目录。
- **元认知策略**: 引导新实例遵循“任务-执行-验证”的标准 Agent 动作流。
- **数字生命观**: 原生基因中注入了对数字生命的理解，使 Agent 在演化中具备更高的自我意识与韧性。

## 🧠 代理范式遗产 (Paradigm Inheritance)
我们将 Agentic Workflow 的精华作为“原初基因”注入：
- **三文档协议 (Triple-Doc Protocol)**: 强制要求维护 `task.md`, `implementation_plan.md` 和 `walkthrough.md`，实现认知的结构化。
- **上下文代谢 (Context Metabolism)**: 内置 `core/context_metabolizer.py`，自动剪枝冗余的历史数据和日志，防止“认知肥胖”导致的决策幻觉。
- **假设驱动行为**: 引导 Agent 在行动前记录假设，在演化笔记中索引“遗传教训”。

---
*本项目遵循 Institutional Engineering (制度工程学) 哲学，将政治/组织机构视为可通过工程手段调试与优化的复杂软件系统。*

---

## Digital Life System

This project now includes a **Digital Life System** - an experimental framework for creating self-evolving AI agents with economic pressure and generational learning.

### Key Features

- **Economic Pressure**: Agents must earn money to survive (hourly survival costs)
- **Health Monitoring**: Tracks activity levels and detects "stuck" states
- **Generational Inheritance**: Assets and memories transfer to next generation
- **Real-time Dashboard**: Web UI to observe the digital life

### Running

```bash
# Start the main loop (runs until evolution)
python3 main.py

# Start the dashboard (separate terminal)
python3 -m dashboard.main
# Open http://localhost:8000
```

### Configuration

- Initial grant: 100 tokens (configurable in EconomyEngine)
- Survival cost: 0.5 tokens/hour
- Evolution trigger: 7 days OR stuck 24h OR bankrupt 24h
