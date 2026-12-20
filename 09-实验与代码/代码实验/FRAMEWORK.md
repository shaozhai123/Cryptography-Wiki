---
title: 密码学实验框架
type: framework
module: "09-实验与代码"
status: Verified
created: 2026-12-20
updated: 2026-12-20
last_checked: 2026-12-20
tags:
  - experiment
  - framework
---

# 密码学实验框架

> 上级入口：[[09-实验与代码/代码实验/README|代码实验]] · 路线图：[[09-实验与代码/代码实验/实验路线图|实验路线图]]

## 1. 设计目标

框架用于统一组织 Python 与 C/C++ 教学实验，满足以下要求：

- Python 用于快速实验、算法验证和标准向量测试。
- C/C++ 用于底层实现、边界检查和性能测试。
- 每个实验由 `experiment.json` 声明代码、来源、测试和运行方式。
- 统一运行器 `lab_runner.py` 发现并执行测试与基准。
- 不依赖 CMake、Ninja 或 pytest；当前环境只需 Python 3 与 `g++`。
- 理论文章与实验代码互相链接。
- 每个实验的 README 写清目的、输入、输出、运行方式和测试用例。
- 自写算法默认是教学代码，不宣称已审计，不作为真实安全方案。

## 2. 目录结构

```text
代码实验/
├── README.md
├── FRAMEWORK.md
├── 实验路线图.md
├── experiment.schema.json
├── lab_runner.py
├── _template/
│   ├── README.md
│   ├── experiment.json
│   └── test_vectors.tsv
└── 01-有限域GF2^8/
    ├── README.md
    ├── experiment.json
    ├── test_vectors.tsv
    ├── verify_gf256.py
    ├── test_gf256_vectors.py
    ├── gf256.hpp
    ├── gf256_tests.cpp
    └── benchmark_gf256.cpp
```

实验目录使用 `<两位编号>-<短名称>/`。编号只增不复用；目录名变更须同步 README、清单和理论文章链接。

## 3. 内容状态

- `Draft`：实验设计、代码或测试尚未完成。
- `Reviewed`：代码与 README 已核查，但关键行为尚未完成运行验证。
- `Verified`：测试已实际运行通过，测试向量、环境和结果可追溯。
- `Needs Update`：标准、实现、依赖或理论文章变化，需要重新验证。

`Verified` 只说明清单中列出的测试通过，不代表完整安全评估。

## 4. 代码分级

### `educational`

用于教学、验证和复现实验。可以自行实现基础算法，但必须明确：

- 非生产代码。
- 未经独立安全审计。
- 不具备完整的安全边界、侧信道防护和密钥生命周期管理。
- 不得直接承载真实密钥、口令或业务数据。

当前所有实验必须使用 `educational`。

### `production`

只允许封装经过验证的成熟密码库，或纳入经过独立安全审计的代码。清单必须填写 `audit_evidence`，记录审计报告、版本和适用范围。

通过本框架测试、通过标准向量或由个人自写实现，均不能作为升级为 `production` 的依据。

## 5. 清单约定

每个实验目录必须包含 `experiment.json`，其结构遵循 `experiment.schema.json`。

核心字段：

- `id`：`两位编号-英文短名称`。
- `status`：四级内容状态之一。
- `security_class`：`educational` 或 `production`。
- `theory_links`：相对 Vault 根目录的理论文章路径。
- `purpose`、`inputs`、`outputs`：实验边界。
- `tests`：Python 或 C++ 测试入口。
- `benchmarks`：性能测试入口，可为空。

## 6. 理论互链规则

- 理论文章链接实验 README。
- 实验 README 在“理论文章”一节反向链接理论文章。
- `experiment.json` 的 `theory_links` 必须指向真实文件。
- 理论文章或实验 README 改名、移动时，同时更新双方链接与清单。

## 7. 运行命令

所有命令在 `09-实验与代码/代码实验/` 下执行：

```powershell
py -3 lab_runner.py validate
py -3 lab_runner.py list
py -3 lab_runner.py test --id 01-finite-field-gf256
py -3 lab_runner.py test-all
py -3 lab_runner.py bench --id 01-finite-field-gf256
```

运行器在实验目录内创建临时编译目录，运行结束后删除，不在 Vault 中保留可执行文件。

## 8. Python 约定

- 优先使用 Python 标准库，不把 pytest 作为必需依赖。
- 测试脚本必须能独立运行并返回非零退出码表示失败。
- 标准向量优先放入共享 TSV 文件，算法实现与测试入口分离。
- 随机实验必须固定随机种子并记录种子值。

## 9. C/C++ 约定

- 当前基线：`g++ 8.1.0`，使用 `-std=c++17`。
- 默认启用 `-O2 -Wall -Wextra -Werror`。
- 头文件只放实验算法与明确接口。
- 测试和性能基准使用独立 `.cpp` 文件。
- 不使用平台专属扩展；编译产物由运行器放入临时目录。

## 10. 安全边界

- 不把自写 AES、RSA、ECC 或后量子实现描述为安全审计版本。
- 不把教学实现用于真实密钥、生产认证或敏感数据保护。
- RSA、ECC、ML-KEM 等实验先验证公开标准向量和参数边界，再讨论性能。
- 涉及攻击算法时仅限公开算法、教学靶场和授权评估。

## 11. 新实验流程

1. 从 `_template/` 复制结构并修改编号和名称。
2. 编写实验 README 与 `experiment.json`。
3. 先完成共享测试向量和失败边界。
4. 分别实现 Python 与 C/C++ 入口，或说明本阶段只实现其中一种语言。
5. 运行 `validate` 和该实验测试。
6. 将实际输出写入 [[09-实验与代码/算法实验/README|算法实验]] 对应记录。
7. 理论文章与实验 README 建立双向链接。
8. 质量和安全边界通过后再设置 `Reviewed` 或 `Verified`。

## 返回

- [[09-实验与代码/代码实验/README|代码实验]]
- [[09-实验与代码/README|实验与代码]]
- [[Index|知识体系导航]]
