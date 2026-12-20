---
title: 代码实验
type: submodule
parent: "09-实验与代码"
status: Reviewed
created: 2026-12-20
updated: 2026-12-20
last_checked: 2026-12-20
tags:
  - experiment
  - code
---

# 代码实验

> 所属模块：[[09-实验与代码/README|实验与代码]] · 上级导航：[[Index|知识体系导航]]

## 统一框架

- [[09-实验与代码/代码实验/FRAMEWORK|密码学实验框架]]：目录、清单、运行器、安全分级和实施流程。
- [[09-实验与代码/代码实验/实验路线图|实验路线图]]：10 个实验方向的依赖顺序与状态。
- `experiment.schema.json`：实验清单结构。
- `lab_runner.py`：零第三方依赖的统一测试与基准运行器。
- `_template/`：新实验复制模板。

## 目录结构

每个实验使用独立的 `<两位编号>-<短名称>/` 目录，至少包含：

- `README.md`：目的、输入、输出、运行方式、测试用例和安全分级。
- `experiment.json`：语言入口、理论链接、测试和基准清单。
- Python 测试或验证脚本。
- C/C++ 源文件与测试文件（当实验声明 C/C++ 入口时）。
- `test_vectors.tsv` 或其他可追溯测试向量。

## 运行命令

在本目录执行：

```powershell
py -3 lab_runner.py validate
py -3 lab_runner.py list
py -3 lab_runner.py test --id 01-finite-field-gf256
py -3 lab_runner.py test-all
py -3 lab_runner.py bench --id 01-finite-field-gf256
```

## 代码分级

- `educational`：教学、验证和研究代码；自行实现不得描述为已审计或生产可用。
- `production`：必须封装成熟密码库并绑定独立安全审计证据。

当前所有实验均为 `educational`。通过测试不等于通过安全审计。

## 约束

- 不存放真实密钥、生产口令或敏感数据。
- 理论文章与实验 README 必须互相链接。
- 未实际运行的实验保持 `Draft`，不得预填通过结果。
- 所有自写实现不得直接用于真实安全方案。
- 运行结果与 [[09-实验与代码/算法实验/README|算法实验]] 记录保持一致。

## 编写入口

- 框架说明：[[09-实验与代码/代码实验/FRAMEWORK|密码学实验框架]]
- 实验路线图：[[09-实验与代码/代码实验/实验路线图|实验路线图]]
- 实验模板：[[90-模板/算法实验模板|算法实验模板]]
- 返回：[[Index|知识体系导航]]

## 当前条目

- [[09-实验与代码/代码实验/01-有限域GF2^8/README|01-有限域GF2^8]]：`Verified`，Python 与 C++17 验证 AES 有限域运算，并包含 C++ 性能基线。
