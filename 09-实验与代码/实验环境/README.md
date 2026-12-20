---
title: 实验环境
type: submodule
parent: "09-实验与代码"
status: Reviewed
created: 2026-12-20
updated: 2026-12-20
last_checked: 2026-12-20
tags:
  - environment
---

# 实验环境

> 所属模块：[[09-实验与代码/README|实验与代码]] · 上级导航：[[Index|知识体系导航]]

## 当前基线

- 操作系统：Windows NT 10.0.26200.0。
- Python：3.14.2。
- C/C++ 编译器：MinGW-w64 `g++ 8.1.0`。
- Python 测试框架：标准库脚本与 `unittest`，不依赖 pytest。
- 构建方式：`g++` 直接编译，不需要 CMake 或 Ninja。
- 编码：源代码与 Markdown 使用 UTF-8；Python 子进程设置 `PYTHONUTF8=1`。

## 运行器约定

- Python 入口由 `lab_runner.py` 使用当前 Python 解释器执行。
- C/C++ 入口由 `CXX` 环境变量或默认 `g++` 编译。
- C++ 默认参数：`-std=c++17 -O2 -Wall -Wextra -Werror`。
- 临时编译目录创建在实验目录内，并在运行后自动删除。
- 每次测试必须记录退出码；性能数字必须注明环境与单次运行限制。

## 环境命令

```powershell
py -3 --version
g++ --version
py -3 lab_runner.py validate
```

## 当前限制

- 当前环境没有 CMake、Ninja、Clang 与 pytest，框架不依赖这些工具。
- 性能基准只代表当前机器与编译器，不能直接外推到其他平台。
- 环境升级后应重新运行 `test-all` 和受影响的基准。

## 关联入口

- [[09-实验与代码/代码实验/FRAMEWORK|密码学实验框架]]
- [[09-实验与代码/代码实验/实验路线图|实验路线图]]
- [[09-实验与代码/算法实验/有限域GF2^8运算验证|有限域 GF(2^8) 运算验证]]
- [[Index|知识体系导航]]
