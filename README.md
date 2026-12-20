# Cryptography Wiki

Cryptography Wiki 是一个以 Obsidian 为本地知识库、以 MkDocs Material 为在线文档站的开源密码学项目。项目同时包含知识文章、算法实验框架、Python/C++ 验证代码和 GitHub Pages 发布配置。

## 项目地址

- GitHub：[shaozhai123/Cryptography-Wiki](https://github.com/shaozhai123/Cryptography-Wiki)
- Gitee：[zheyue1215/cryptography-wiki](https://gitee.com/zheyue1215/cryptography-wiki)

两个平台保持相同提交和分支内容。

## 内容结构

- `00-项目治理`：贡献、命名、引用和安全规则。
- `01`–`08`：数学基础、对称密码、公钥密码、协议、分析、工程、后量子与论文资料。
- `09-实验与代码`：Python/C++ 教学实验、测试向量和复现记录。
- `90-模板`：知识文章、论文阅读和算法实验模板。
- `91-附件`：图片、文献、数据和其它附件。
- `tools/`：Obsidian → MkDocs 转换、构建与链接检查工具。
- `mkdocs.yml`：Material 主题、分类导航、中文搜索、LaTeX 与 Mermaid 配置。
- `.github/workflows/deploy-pages.yml`：GitHub Pages 自动发布。
- `.github/workflows/maintenance.yml`：Pull Request、推送和每周维护检查。

## 本地使用

### Obsidian

直接将该仓库作为 Obsidian Vault 打开。项目原始页面使用 Obsidian WikiLink；在线构建不会改写这些 Markdown 源文件。

关系图谱已共享到 `.obsidian/graph.json`，默认隐藏同名 `README`、模板、构建目录和维护文件，并按知识模块着色。打开 [[00-项目治理/密码学术语关系图|密码学术语关系图]] 后启动 Graph view，可获得以术语和正式知识页为中心的图谱。

### 构建在线文档

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python tools\build_site.py build
```

构建结果位于 `site/`。本地预览：

```powershell
.\.venv\Scripts\python tools\build_site.py serve
```

### 运行算法实验

```powershell
cd 09-实验与代码/代码实验
py -3 lab_runner.py validate
py -3 lab_runner.py test-all
py -3 lab_runner.py bench-all
```

## 开源兼容方案

- `Home.md` 在站点中映射为 `index.md`。
- `Index.md` 在站点中映射为 `knowledge-index.md`。
- WikiLink、Callout 和标题锚点在临时构建目录中转换。
- MkDocs 使用 `--strict` 构建，随后检查生成的 HTML 内部链接与锚点。
- 构建临时目录和 `site/` 不提交到 Git。

## 安全边界

- 当前自写算法均为 `educational` 教学与验证代码。
- 未经独立安全审计，不得描述为生产密码库。
- 不提交真实密钥、Token、口令、生产配置或个人敏感信息。
- 不以仓库测试结果替代安全审计。

## 贡献

分支模型、提交规范、质量检查与敏感信息要求见 [CONTRIBUTING.md](CONTRIBUTING.md)。

- `main`：稳定版本。
- `dev`：日常集成。
- `feature/*`：功能开发。

## 长期维护

- [MAINTENANCE.md](MAINTENANCE.md)：检查矩阵、质量评分、标准更新和维护周期。
- [ROADMAP.md](ROADMAP.md)：知识、实验和发布路线图。
- [CHANGELOG.md](CHANGELOG.md)：版本变更记录。
- [CONTRIBUTING.md](CONTRIBUTING.md)：贡献、分支、提交和审核规范。

## 许可证

本项目采用 [MIT License](LICENSE)。
