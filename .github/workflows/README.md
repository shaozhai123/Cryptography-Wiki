---
title: GitHub Pages 发布工作流
type: deployment
status: Verified
last_checked: 2026-12-20
---

# GitHub Pages 发布工作流

`deploy-pages.yml` 在推送到 `main` 或 `master` 分支、或手动触发时执行：

1. 检出仓库。
2. 安装 Python 3.12。
3. 根据 `requirements.txt` 安装 MkDocs Material 与中文搜索依赖。
4. 运行 `python tools/build_site.py build`。
5. 将 `site/` 上传为 GitHub Pages artifact。
6. 使用 `actions/deploy-pages@v4` 发布。

仓库需要在 GitHub 的 **Settings → Pages → Build and deployment** 中将 Source 设为 **GitHub Actions**。

工作流设置：

```yaml
SITE_URL: https://<owner>.github.io/<repository>/
```

如果仓库本身是 `<owner>.github.io`，需要把 `SITE_URL` 调整为根域名。

## 权限

- `contents: read`
- `pages: write`
- `id-token: write`

工作流不会修改 Obsidian Markdown，只使用生成后的 `site/`。

## 维护工作流

`maintenance.yml` 在 Pull Request、`main`/`dev` 推送和手动触发时运行本地维护检查；每周一定时运行外部参考资料审计。检查报告作为 GitHub Actions artifact 上传。
