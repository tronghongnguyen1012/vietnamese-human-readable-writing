<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/banner-en-dark.svg">
    <img src="assets/banner-en-light.svg" alt="ViWrite — AI writes. Humans understand." width="840">
  </picture>
</p>

<p align="center">
  <a href="./CHANGELOG.md"><img src="https://img.shields.io/badge/main-v4.5.0--beta-0F766E?style=flat-square" alt="Main branch v4.5.0-beta"></a>
  <a href="https://agentskills.io"><img src="https://img.shields.io/badge/spec-agentskills.io-1E293B?style=flat-square" alt="Agent Skills Spec"></a>
  <a href="https://skills.sh"><img src="https://img.shields.io/badge/CLI-skills.sh-0D9488?style=flat-square" alt="skills.sh"></a>
  <a href="./LICENSE"><img src="https://img.shields.io/badge/license-MIT-0F766E?style=flat-square" alt="MIT License"></a>
</p>

<p align="center">
  <a href="./README.md">Tiếng Việt</a> · <strong>English</strong> · <a href="./INSTALL.md">Installation Guide</a> · <a href="./examples/README.md">Real Examples</a> · <a href="./docs/compatibility-and-smoke-test.md">Compatibility &amp; Tests</a>
</p>

**ViWrite** is an Agent Skill that helps AI write natural, clear and technically accurate Vietnamese. It guides AI to communicate like a colleague who understands the subject: identify what readers need, organize information so they can follow it, and preserve the facts that matter.

Designed for Antigravity, Claude Code, Codex and Cursor. Free and open source under the MIT License.

## Quick start

You need Node.js (see [INSTALL.md](./INSTALL.md) for version requirements). Run this command and select your agent:

```bash
npx skills add tronghongnguyen1012/vietnamese-human-readable-writing
```

On Windows PowerShell, if execution policy blocks `npx.ps1` or Developer Mode is disabled:

```powershell
npx.cmd --yes skills add tronghongnguyen1012/vietnamese-human-readable-writing --copy
```

Add `-g` to install globally instead of for the current project. Start a new agent session and try a Vietnamese prompt:

> Giải thích transaction outbox hoạt động như thế nào, vì sao cần nó và cho một ví dụ thực tế.

The skill is designed to activate when the agent recognizes a Vietnamese writing task. You can also request `vietnamese-human-readable-writing` explicitly if your agent supports direct skill invocation. No separate service is required.

**Compatibility note:** Skills CLI installation was tested on Windows with earlier versions. Native workspace skill loading was verified on Antigravity with skill v4.2. Live testing on Claude Code, Codex, Cursor and the standalone `agy` binary is still pending. Native plugin packages remain experimental. See the [installation, update, removal and version-pinning guide](./INSTALL.md).

## What problem does ViWrite solve?

Sometimes you understand every technical term in an AI-generated Vietnamese document, yet still need to read a paragraph several times to understand its point. Other responses sound fluent but silently change a business rule or add details that were never agreed upon.

ViWrite guides the agent toward clearer communication while retaining technical depth.

### Before and after

The short examples below illustrate the skill's rules. They are not v4.5 benchmark outputs.

**More natural Vietnamese**

| Before | After |
|---|---|
| Hệ thống tiến hành việc thực hiện gửi thông báo đến người dùng sau khi có sự hoàn tất của giao dịch. | Hệ thống gửi thông báo cho người dùng sau khi giao dịch hoàn tất. |

The system notifies the user when the transaction completes, without redundant administrative phrasing.

**Preserve the business rule**

| Source | Clearer wording |
|---|---|
| Hỗ trợ phân bổ giá trị thanh toán bằng tối đa 3 phương thức cho một đơn hàng đơn lẻ, trừ đơn dưới mức sàn. | Cho phép thanh toán một đơn hàng bằng tối đa 3 phương thức; không áp dụng cho đơn dưới mức sàn. |

The rewrite preserves both the three-method maximum and the minimum-value exception.

**Do not invent missing facts**

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/before-after-dark.svg">
    <img src="assets/before-after.svg" alt="H2-10 evaluation case: handling missing source information" width="840">
  </picture>
</p>

The image shows historical evaluation case H2-10. Browse [full examples and recorded outputs](./examples/README.md).

## When to use it

| Task | What the skill guides the agent to do |
|---|---|
| Chat and Q&A | Follow the conversation without turning simple questions into reports. |
| Email, Slack, Teams, announcements | Make the outcome, impact and next action clear. |
| Technical explanations | Explain mechanisms at the reader's level without losing necessary detail. |
| PRDs, BRDs, user stories, acceptance criteria, business rules | Clarify conditions, exceptions and unresolved implementation decisions. |
| IDDs, SADs, API specs, RFCs, runbooks | Preserve terminology, parameters and consistency across prose, tables and diagrams. |
| Reviews and incident analysis | Separate verified facts, hypotheses and missing information. |

Not intended for pure code generation, math-only tasks or work with no Vietnamese output.

## How it works

ViWrite is not designed to force every answer to be shorter or to evade AI detection. Its goal is to help readers understand the subject accurately and use the information.

- Understand the content and the reader before writing; reorganize ideas when useful instead of merely polishing sentences.
- Preserve meaning, including distinctions such as `>` versus `>=`, “may” versus “will”, and “should” versus “must”.
- Do not invent facts. Identify unresolved or conflicting requirements in specifications and handle missing information appropriately in end-user communications.
- Explain technical mechanisms clearly, preserve accurate terminology and keep a rule's conditions and exceptions together.
- Avoid mechanical phrasing, clichés, excessive formatting and conclusions that add no information.

Read the full [SKILL.md](./skills/vietnamese-human-readable-writing/SKILL.md) and [reference documents](./skills/vietnamese-human-readable-writing/references/). The agent is instructed to load specialized references only when the task needs them.

## Evaluation

These results belong to the versions evaluated, not to v4.5.

| Version | Result |
|---|---|
| v4 | Won 20/24 cases (83.3%) against default AI in automated blind evaluation; 0/24 versus 8/24 serious errors. |
| v4.1 | 0/9 serious errors in targeted regression cases. |
| v4.2 | 7/7 cases passed Gate 0 (no Critical/Major errors) on Gemini 4 Neon; native workspace skill loading verified on Antigravity. |

The evaluation rounds used small samples, primarily model judges and subagents. The v4.2 native experiment did not isolate a completely skill-free baseline because v4.1 remained installed globally. Reading comprehension time has not been measured with an independent group of Vietnamese readers, and v4.3–v4.5 have not undergone full quality reevaluation. These results do not guarantee improvements for every model or document.

See the [v4.2 native validation report](./evaluation/v4.2-rc/native-validation-report.md), [v4.1 stabilization report](./evaluation/v4.1-stabilization-report.md), [datasets and results](./evaluation/) and [compatibility matrix](./docs/compatibility-and-smoke-test.md).

## Documentation and contributions

| Document | Contents |
|---|---|
| [INSTALL.md](./INSTALL.md) | Installation, updates, removal and agent-specific setup. |
| [Examples](./examples/README.md) | Actual inputs and outputs. |
| [CHANGELOG.md](./CHANGELOG.md) | Version history, changes and evaluation status. |
| [Evaluation](./evaluation/) | Test datasets, raw results and reports. |
| [Research](./research/research-report.md) · [Design decisions](./docs/DESIGN_DECISIONS.md) | Research background and design rationale. |

If ViWrite produces unclear wording, changes the meaning or mishandles missing information, open a [GitHub Issue](https://github.com/tronghongnguyen1012/vietnamese-human-readable-writing/issues). Include the original prompt, output, model/agent and skill version if possible. Remove private or internal information before sharing.

ViWrite is distributed under the [MIT License](./LICENSE).
