# A Dark World — Agentic Engineering Workspace

Workspace thực hành lộ trình **L2c → L3a Roadmap (Knowledge Flow)** bắt đầu từ nền tảng **L1**, gắn trực tiếp vào quá trình phát triển **A Dark World** (Unity `6000.7.1f1` WebGL game).

## Định hướng dự án *A Dark World*
- **Cảm hứng gameplay:**
  1. **Trại sinh tồn & Khởi đầu tối giản (*A Dark Room*):** Đốt lửa, quản lý sinh tồn, mở khóa dân làng/công trình và thám hiểm thế giới.
  2. **Chiến đấu Roguelike (*Soul Knight / Enter the Gungeon*):** Di chuyển 2D top-down, ngắm bắn theo hướng con trỏ, né đòn (dodge roll/i-frame), giới hạn nhịp độ thay vì spam nút.
  3. **Thu thập tài nguyên chủ động (*Stardew Valley / Graveyard Keeper*):** Tương tác node tài nguyên bằng công cụ, quản lý stamina, nhặt vật phẩm rơi.
  4. **Thám hiểm & Sinh bản đồ (*A Dark Room* + *Roguelike*):** Khám phá vùng tối bên ngoài trại và các khu vực được sinh theo quy tắc.
- **Định hướng kỹ thuật & Asset:**
  - Nền tảng: **Unity 6 (`6000.7.1f1`)**, **URP 2D**, **New Input System**, build **WebGL** host trên GitHub.
  - Phong cách hình ảnh: **Pixelated 2D**.
  - Asset (pixel art, SFX, BGM): Cho phép **AI Agent sinh placeholder** ở giai đoạn Proof of Concept (PoC), kiến trúc tách rời dữ liệu/asset để nghệ sĩ có thể thay thế về sau.
  - Quy trình phát triển: **Pure Agentic Programming** — con người tập trung vào kiểm duyệt (review), làm rõ ý tưởng mơ hồ và kiểm soát chất lượng thông qua spec & verification.

## Theo dõi lộ trình học tập (L1 → L2c → L3a)

| Giai đoạn | Module / Bài | Trạng thái | Thư mục |
| :--- | :--- | :--- | :--- |
| **1 · Prompting** | **P01 · Instruction & Context Design** | `Done` | [P01-instruction-context-design](./01-prompting/P01-instruction-context-design/README.md) |
| **1 · Prompting** | **P02 · Few-shot Examples** | `Done` | [P02-few-shot-examples](./01-prompting/P02-few-shot-examples/README.md) |
| **1 · Prompting** | **P03 · Prompt Robustness** | `Done` | [P03-prompt-robustness](./01-prompting/P03-prompt-robustness/README.md) |
| **2 · Skill** | **S01 · Agent Skill Anatomy** | `Done` | [S01-agent-skill-anatomy](./02-skill/S01-agent-skill-anatomy/README.md) · [SKILL.md](../.agents/skills/unity-webgl-code-review/SKILL.md) |
| **2 · Skill** | **S03 · Skill Testing and Safety** | `Done` | [S03-skill-testing-and-safety](./02-skill/S03-skill-testing-and-safety/README.md) |
| **2 · Skill** | **S04 · Description & Trigger Engineering** | `Done` | [S04-description-and-trigger-engineering](./02-skill/S04-description-and-trigger-engineering/README.md) · [SKILL.md](../.agents/skills/adarkworld-spec-interview/SKILL.md) |
| **2 · Skill** | **S05 · Skill Runtime: Tools, Scripts & Permissions** | `Done` | [S05-skill-runtime-tools-permissions](./02-skill/S05-skill-runtime-tools-permissions/README.md) |
| **2 · Skill** | **S06 · Skill Instructions: Workflows & Feedback Loops** | `Done` | [S06-skill-instructions-workflows-loops](./02-skill/S06-skill-instructions-workflows-loops/README.md) · [SKILL.md](../.agents/skills/adarkworld-unity-test-gen/SKILL.md) |
| **2 · Skill** | **S07 · Skill Distribution & Lifecycle** | `Done` | [S07-skill-distribution-and-lifecycle](./02-skill/S07-skill-distribution-and-lifecycle/README.md) · [CODEOWNERS](../.github/CODEOWNERS) |
| **3 · Tool & MCP** | **T01 · Tool Schemas** | `Done` | [T01-tool-schemas](./03-tool-mcp/T01-tool-schemas/README.md) · [tools-schema.json](./03-tool-mcp/T01-tool-schemas/schemas/tools-schema.json) |
| **3 · Tool & MCP** | **T02 · MCP Architecture** | `Done` | [T02-mcp-architecture](./03-tool-mcp/T02-mcp-architecture/README.md) · [adarkworld_mcp_server.py](./03-tool-mcp/T02-mcp-architecture/server/adarkworld_mcp_server.py) |
| **3 · Tool & MCP** | **T03 · MCP Permissions & Boundaries** | `Done` | [T03-permissions-and-boundaries](./03-tool-mcp/T03-permissions-and-boundaries/README.md) · [mcp-permissions-policy.json](./03-tool-mcp/T03-permissions-and-boundaries/config/mcp-permissions-policy.json) |
| **4 · Agent** | **A01 · Agent Loop** *(+ Pixel Asset Skill)* | `Done` | [A01-agent-loop](./04-agent/A01-agent-loop/README.md) · [adarkworld-pixel-asset-gen](../.agents/skills/adarkworld-pixel-asset-gen/SKILL.md) |
| **4 · Agent** | **A02 · Planning & State** | `Done` | [A02-planning-and-state](./04-agent/A02-planning-and-state/README.md) · [plan.json](./04-agent/A02-planning-and-state/outputs/plan.json) · [state.json](./04-agent/A02-planning-and-state/outputs/state.json) |
| **4 · Agent** | **A03 · Agent Evaluation** | `Done` | [A03-agent-evaluation](./04-agent/A03-agent-evaluation/README.md) · [evaluator.py](./04-agent/A03-agent-evaluation/src/evaluator.py) |
| **4 · Agent** | **A04 · Agent Runtime & Tool Belt** | `Done` | [A04-runtime-and-tool-belt](./04-agent/A04-runtime-and-tool-belt/README.md) · [runtime-config.json](./04-agent/A04-runtime-and-tool-belt/config/runtime-config.json) |
| **4 · Agent** | **A05 · Context Engineering & Memory** | `Done` | [A05-context-and-memory](./04-agent/A05-context-and-memory/README.md) · [a05-token-comparison.json](./04-agent/A05-context-and-memory/results/a05-token-comparison.json) |
| **4 · Agent** | **A06 · Guardrails: Hooks, Permissions & HITL** | `Done` | [A06-guardrails-hooks-hitl](./04-agent/A06-guardrails-hooks-hitl/README.md) · [hooks.json](./04-agent/A06-guardrails-hooks-hitl/config/hooks.json) |
| **4 · Agent** | **A07 · Subagents** | `Done` | [A07-subagents](./04-agent/A07-subagents/README.md) · [subagents-catalog.json](./04-agent/A07-subagents/specs/subagents-catalog.json) |
| **4 · Agent** | **A08 · Observability & Failure Modes** | `Done` | [A08-observability-failure-modes](./04-agent/A08-observability-failure-modes/README.md) · [failure-modes.json](./04-agent/A08-observability-failure-modes/taxonomy/failure-modes.json) |
| **5 · Multi-agent** | **M01 · Agent Multiplexing** | `Done` | [M01-agent-multiplexing](./05-multi-agent/M01-agent-multiplexing/README.md) · [m01-reconciliation.json](./05-multi-agent/M01-agent-multiplexing/results/m01-reconciliation.json) |
| **5 · Multi-agent** | **M02 · Delegation Contracts** | `Done` | [M02-delegation-contracts](./05-multi-agent/M02-delegation-contracts/README.md) · [DELEGATE-M02-FEAT03.md](./05-multi-agent/M02-delegation-contracts/contracts/DELEGATE-M02-FEAT03.md) |
| **5 · Multi-agent** | **M03 · Result Reconciliation** | `Done` | [M03-result-reconciliation](./05-multi-agent/M03-result-reconciliation/README.md) · [RECONCILIATION_DECISION.md](./05-multi-agent/M03-result-reconciliation/outputs/RECONCILIATION_DECISION.md) |
| **6 · Orchestrator** | **O01 · Routing & Worker Orchestration** | `Done` | [O01-routing-worker-orchestration](./06-orchestrator/O01-routing-worker-orchestration/README.md) · [orchestrator.py](./06-orchestrator/O01-routing-worker-orchestration/src/orchestrator.py) |
| **6 · Orchestrator** | **O02 · Retries & Budgets** | `Done` | [O02-retries-and-budgets](./06-orchestrator/O02-retries-and-budgets/README.md) · [retry_budget_executor.py](./06-orchestrator/O02-retries-and-budgets/src/retry_budget_executor.py) |
| **6 · Orchestrator** | **O03 · Evaluator & Aggregation** | `Done` | [O03-evaluator-and-aggregation](./06-orchestrator/O03-evaluator-and-aggregation/README.md) · [evaluator_aggregator.py](./06-orchestrator/O03-evaluator-and-aggregation/src/evaluator_aggregator.py) |
| **7–9 · Workflow, Harness, RAG** | Workflow, Harness & RAG (song song hiện thực game) | `Next` | — |
