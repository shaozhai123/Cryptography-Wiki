---
title: 在线文档工具
type: build-tooling
status: Verified
last_checked: 2026-12-20
---

# 在线文档工具

本目录保存在线发布所需的配置转换和检查脚本，不参与 Obsidian 内部链接转换。

## 文件

- `build_site.py`：从未修改的 Obsidian Vault 生成临时 MkDocs 源目录、构建并检查站点。
- `obsidian_compat.py`：转换 WikiLink、嵌入、Callout 和标题锚点。
- `mkdocs_slug.py`：MkDocs 与转换脚本共享的标题 slugify。
- `check_site.py`：检查生成 HTML 的内部链接、资源和锚点。
- `maintenance_check.py`：执行仓库维护检查、外部链接检查和质量评分。
- `terminology_rules.json`：术语统一与弃用写法规则。
- `standards_registry.json`：标准版本、官方来源和下次复核日期。
- `site_assets/`：MathJax 配置等站点静态资源。

## 本地构建

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python tools\build_site.py build
```

构建输出位于 `site/`。临时源目录 `build/mkdocs-src/` 会在构建完成后自动删除。

## 本地预览

```powershell
.\.venv\Scripts\python tools\build_site.py serve
```

默认地址为 `http://127.0.0.1:8000/`。

## 长期维护检查

```powershell
.\.venv\Scripts\python tools\maintenance_check.py --report build\maintenance-report.md
```

外部参考资料审计：

```powershell
.\.venv\Scripts\python tools\maintenance_check.py --check-external
```

质量评分只衡量来源、结构、验证证据、复现性和链接完整性，不代表 AI 对技术正确性的判定。

## 兼容原则

- 不修改原始 Obsidian Markdown。
- WikiLink 转换为相对 Markdown 链接。
- Obsidian Callout 转换为 Material Admonition。
- `Home.md` 在站点中映射为 `index.md`，`Index.md` 映射为 `knowledge-index.md`。
- 原 Vault 中的 `Home.md` 与 `Index.md` 文件名保持不变。
