---
title: 实验模板
type: experiment-template
module: "09-实验与代码"
status: Draft
created: 2026-12-20
updated: 2026-12-20
last_checked: 2026-12-20
tags:
  - experiment
  - template
---

# 实验模板

> [!warning] 代码分级
> 本模板默认用于 `educational` 教学实验。自行实现的算法代码未经安全审计，不作为生产安全方案。

## 实验目的

说明实验要验证的数学性质、算法行为、标准向量或性能问题。

## 理论文章

填写相对 Vault 根目录的理论文章路径，并建立双向链接。

## 输入

- 参数和位宽。
- 标准输入、测试向量或随机种子。
- 不允许包含真实密钥和敏感数据。

## 输出

- 实际运行结果。
- 测试通过数、失败信息和版本信息。
- 如包含基准，记录耗时、环境与校验值。

## 测试用例

`test_vectors.tsv` 放共享标准向量，至少覆盖正常输入、边界输入和失败条件。

## 运行方式

在 `代码实验/` 目录使用：

```powershell
py -3 lab_runner.py test --id XX-short-name
```

## 代码分级

- 默认：`educational`。
- `production` 必须关联独立审计证据，教学实现不得使用该分级。

## 当前状态

`Draft`。复制后填写实验编号、目标、语言入口和测试清单。
