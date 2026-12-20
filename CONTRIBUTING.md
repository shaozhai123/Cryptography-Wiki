# 贡献规范

## 分支模型

- `main`：稳定、可发布版本，只接受经过验证的合并。
- `dev`：日常开发集成分支。
- `feature/<主题>`：新功能或内容建设，从 `dev` 创建，完成后合并回 `dev`。
- `fix/<主题>`：缺陷修复；紧急稳定修复需同时说明是否回合到 `main`。

禁止向公共分支强制推送或改写已发布历史。

## 提交规范

推荐使用 Conventional Commits：

```text
<type>(<scope>): <summary>
```

常用类型：

- `feat`：新增知识、实验或站点功能。
- `fix`：修正内容、链接、代码或构建问题。
- `docs`：文档与说明更新。
- `test`：测试与验证用例。
- `refactor`：不改变外部行为的重构。
- `build`：依赖、构建或发布配置。
- `chore`：仓库维护。

示例：

```text
feat(math): add modular arithmetic article
fix(site): resolve Obsidian heading anchors in MkDocs
docs(repo): add contribution and branch conventions
```

一次提交聚焦一个主题，避免把内容撰写、实验实现和无关注释更新混在同一提交。

## 开发流程

1. 从 `dev` 创建 `feature/<主题>` 或 `fix/<主题>`。
2. 完成内容和代码，并补充必要测试。
3. 运行相关质量检查。
4. 提交 Pull Request / Merge Request 到 `dev`。
5. 经验证后再将稳定版本合并到 `main`。

## 长期维护入口

- 维护周期、质量评分、发布流程和更新清单见 [MAINTENANCE.md](MAINTENANCE.md)。
- 版本方向见 [ROADMAP.md](ROADMAP.md)。
- 版本变更记录见 [CHANGELOG.md](CHANGELOG.md)。

## 质量检查

统一入口：

```powershell
.\.venv\Scripts\python tools\maintenance_check.py --report build\maintenance-report.md
```

外部参考资料检查：

```powershell
.\.venv\Scripts\python tools\maintenance_check.py --check-external
```

### 算法实验

```powershell
cd 09-实验与代码/代码实验
py -3 lab_runner.py validate
py -3 lab_runner.py test-all
py -3 lab_runner.py bench-all
```

### 在线文档

```powershell
.\.venv\Scripts\python tools\build_site.py build
```

### 发布前

- 检查 Markdown、WikiLink、锚点和导航覆盖。
- 检查代码和实验结果是否来自实际运行。
- 运行统一维护检查器并满足质量评分门禁。
- 检查术语规则、重复内容和标准复核日期。
- 检查外部官方来源和 DOI。
- 检查 LICENSE、README 和构建说明。
- 扫描个人信息、Token、密码、私钥和本地绝对路径。
- 确认没有把教学代码描述为已审计或生产安全代码。
- 更新 `CHANGELOG.md`，并按语义化版本确定发布版本。

## 敏感信息

禁止提交：

- 访问令牌、OAuth Token、Cookie 和密码。
- 私钥、证书私钥、真实密钥或 `.env` 密钥。
- 个人地址、电话号码、身份信息和不必要的本机路径。
- 生产日志、未脱敏数据和未授权材料。

凭据必须通过安全凭据管理器、CI Secret 或官方授权机制提供，不能写入脚本、README、提交历史或远端 URL。

## 内容规则

- 优先引用标准、RFC、原始论文和官方文档。
- 明确区分事实、推论和个人判断。
- 未实际运行的结果不得写成通过。
- 知识文章标明内容状态和最后核查日期。
- 理论文章与实验代码保持双向链接。
- 术语使用以 `00-项目治理/术语表.md` 为准。
- 标准版本在 `tools/standards_registry.json` 中登记。

## 质量评分与审核

- 自动评分只衡量来源、结构、验证证据、复现性和链接完整性。
- 自动评分不判定语义技术正确性，不能替代领域审阅。
- `Reviewed` 和 `Verified` 页面得分不得低于 80。
- `Verified` 必须绑定实际运行输出、标准向量或独立计算证据。
- 技术争议需记录不同来源和评审意见，不能用“AI 已评分”作为结论。

## 每次更新检查清单

- [ ] 内容范围和目标模块明确。
- [ ] 标准、论文、RFC 或官方资料已核对。
- [ ] 中英文术语符合术语表。
- [ ] 没有重复已有文章或段落。
- [ ] 内部链接和标题锚点有效。
- [ ] 实验代码、测试向量和实际输出一致。
- [ ] 维护检查器通过。
- [ ] MkDocs strict 构建通过。
- [ ] `CHANGELOG.md` 已更新。

## 许可证

提交贡献即表示同意按本仓库的 MIT License 发布。
