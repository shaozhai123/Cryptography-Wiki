# Cryptography Wiki 长期维护机制

本文定义仓库的例行检查、内容质量评分、标准与论文更新、版本发布和故障处理规则。所有维护动作以可复查证据为准。

## 1. 维护原则

1. **证据优先**：技术准确性由标准、RFC、论文、实测输出和人工复核支撑。
2. **不依赖 AI 自评**：自动化只统计结构、来源、状态、链接和运行证据，不输出“技术正确”的 AI 结论。
3. **可复现**：代码实验必须记录环境、命令、测试向量和实际结果。
4. **可回滚**：变更走分支和提交，不使用强制推送或覆盖公共历史。
5. **安全发布**：敏感信息、本地路径、密钥和个人数据不得进入仓库。
6. **双平台一致**：稳定发布后验证 GitHub 与 Gitee 的分支 SHA 和公开内容。

## 2. 自动检查矩阵

| 检查 | 内容 | 主要命令 |
|:---|:---|:---|
| Markdown 格式 | UTF-8、LF、尾随空格、fenced code、Frontmatter、表格链接 | `maintenance_check.py` |
| 内部链接 | WikiLink、标题锚点、本地 Markdown 链接 | `maintenance_check.py` |
| 文档完整性 | 目录 README、文章结构、模块七项内容、实验字段 | `maintenance_check.py` |
| 代码测试 | Python/C++ 实验清单、共享向量和测试 | `lab_runner.py test-all` |
| 网站一致性 | Obsidian 转换、84+ 页面导航、HTML 链接和锚点 | `build_site.py build` |
| 参考资料链接 | 外部官方来源、DOI 和标准链接 | `maintenance_check.py --check-external` |
| 重复内容 | 文件哈希、知识标题、长段落重复 | `maintenance_check.py` |
| 术语一致性 | 统一术语和已弃用写法 | `terminology_rules.json` |
| 过期标准 | 标准登记、复核日期、废止编号 | `standards_registry.json` |
| 质量评分 | 技术证据、来源、完整性、复现性和链接 | `maintenance_check.py` |

## 3. 本地维护命令

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python tools\maintenance_check.py --report build\maintenance-report.md
```

包含外部参考资料检查：

```powershell
.\.venv\Scripts\python tools\maintenance_check.py --check-external --report build\maintenance-report.md
```

单独运行实验：

```powershell
cd 09-实验与代码/代码实验
py -3 lab_runner.py validate
py -3 lab_runner.py test-all
```

## 4. 内容质量评分

评分是“维护证据与结构完整性指标”，不是对语义正确性的自动判决，也不构成安全审计。

| 维度 | 分值 | 证据 |
|:---|---:|:---|
| 技术准确性 | 20 | 状态、`last_checked`、验证章节、实际测试或标准向量 |
| 来源可靠性 | 20 | 官方标准、RFC、DOI、作者官方资料和出版社来源 |
| 内容完整性 | 20 | 定义/目标、术语/范围、正文、关联链接和参考资料 |
| 代码可复现性 | 20 | 环境、命令、测试、实际输出和代码链接；无代码页面为 `N/A` |
| 内部链接完整性 | 20 | WikiLink、本地链接和标题锚点有效 |

无代码页面的总分按适用维度归一化到 100。

等级：

- `A`：90–100。
- `B`：75–89。
- `C`：60–74。
- `D`：0–59。

门禁：

- `Reviewed` 或 `Verified` 页面得分必须不低于 80。
- `Verified` 必须包含实际验证章节、测试或可运行实验证据。
- 草稿和 skeleton 页面允许低分，但必须保留明确状态。
- 自动评分不能代替领域审阅；有争议的技术结论必须记录反方证据并人工确认。

## 5. 内容状态

- `Draft`：结构、来源或技术边界尚未完成。
- `Reviewed`：已对照权威来源完成人工/作者核查。
- `Verified`：在 `Reviewed` 基础上，关键公式、标准向量或代码测试已实际运行。
- `Needs Update`：标准、论文、结论或实现边界已发现变化，等待修订。

不得因自动评分较高而把文章改为 `Reviewed` 或 `Verified`。

## 6. 维护周期

### 每次提交或 Pull Request

- 运行 Markdown、内部链接、完整性、代码测试、网站构建、重复内容、术语和标准检查。
- 修改知识文章时更新 `last_checked`。
- 修改代码时更新实验 README、测试向量和算法实验记录。

### 每周

- GitHub Actions 定时运行外部参考资料检查。
- 检查标准登记中的复核日期和失效链接。
- 检查依赖更新与安全公告。

### 每月

- 抽查新增论文 DOI、作者、会议/期刊和撤稿/勘误状态。
- 清理重复条目、占位内容和长期 `Draft` 模块。
- 复核质量评分最低且状态为 `Reviewed`/`Verified` 的页面。

### 每季度

- 复核 `ROADMAP.md` 优先级。
- 检查核心标准是否存在新版本。
- 审查实验代码安全声明、依赖和复现步骤。
- 评审术语表与命名一致性。

## 7. 标准过期处理

标准登记位于 `tools/standards_registry.json`。

发现新版本、勘误、替代或废止时：

1. 将受影响页面标记为 `Needs Update`。
2. 更新登记表当前版本、官方 URL、复核日期和替代关系。
3. 更新正文、测试向量和实验代码。
4. 运行测试和引用检查。
5. 完成后恢复状态并记录到 `CHANGELOG.md`。

## 8. 论文资料更新

论文、标准和 RFC 的登记与更新步骤见站点页面：

- `08-论文与标准/资料维护流程.md`

原则：

- 优先使用 DOI、官方页面和原始论文。
- 修订版、勘误、撤稿必须显式记录。
- 旧附件不覆盖，按版本保存。
- 资料变化必须同步关联知识文章和实验结论。

## 9. 版本发布流程

采用语义化版本 `MAJOR.MINOR.PATCH`：

- `MAJOR`：不兼容的目录、API 或发布结构变化。
- `MINOR`：新增模块、实验、功能或重要内容。
- `PATCH`：修复、链接、术语和文档维护。

发布步骤：

1. 从 `dev` 创建 `feature/*` 或 `fix/*`。
2. 完成变更和质量检查。
3. 更新 `CHANGELOG.md`，把变更从 `Unreleased` 移入目标版本。
4. 合并到 `dev` 并再次运行检查。
5. 通过 Pull Request 将 `dev` 合并到 `main`。
6. 在 `main` 创建 `vX.Y.Z` 标签。
7. 推送 `main`、`dev` 和目标标签到 GitHub 与 Gitee。
8. 比较两端分支/标签 SHA，并检查 GitHub Pages 构建。

禁止在公共分支强制推送或删除已有发布标签。

## 10. 每次更新检查清单

- [ ] 改动范围与对应模块明确。
- [ ] 技术结论有标准、RFC、论文或官方资料支撑。
- [ ] 标准版本、DOI 和链接已核对。
- [ ] 中英文术语与术语表一致。
- [ ] 新内容没有与现有文章重复。
- [ ] `last_checked`、内容状态和来源字段已更新。
- [ ] 内部 WikiLink 和标题锚点有效。
- [ ] Markdown 格式检查通过。
- [ ] Python/C++ 测试通过。
- [ ] MkDocs strict 构建和 HTML 链接检查通过。
- [ ] 外部参考资料检查无 404/410。
- [ ] 质量评分满足当前状态门禁。
- [ ] 未包含 Token、密码、私钥、个人路径或敏感数据。
- [ ] `CHANGELOG.md` 已更新。
- [ ] 发布时 GitHub/Gitee 内容一致。

## 11. 故障处理

- 链接失效：先标记受影响页面，再查找官方替代来源。
- 标准更新：标记 `Needs Update`，建立迁移任务并保留旧版本差异。
- 测试失败：阻止合并，记录失败环境和实际输出。
- 敏感信息误入：立即停止发布，撤销有效凭据，按仓库历史处置流程清理。
- 双平台漂移：以同一提交 SHA 重新同步，禁止用强制推送掩盖差异。

