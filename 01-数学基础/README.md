---
title: 数学基础
type: module
module_id: "01"
status: Reviewed
created: 2026-12-20
updated: 2026-12-20
last_checked: 2026-12-20
tags:
  - mathematics
  - module
---

# 01-数学基础

> 上级导航：[[Index|知识体系导航]] · 项目首页：[[Home|Cryptography Wiki]]

## 1. 模块介绍

数学基础模块整理理解密码算法、协议与安全证明所需的数学工具。本模块不把数学结论与密码学安全性直接等同，而是说明定义、前提、推导过程以及这些工具在后续模块中的使用位置。

本模块覆盖四条主线：

- 数论：整数运算、同余、最大公因数、模逆元、欧拉定理与中国剩余定理。
- 抽象代数：群、环、域、多项式环、商环与有限域。
- 概率与信息论：随机变量、概率界限、统计距离、熵与随机性。
- 计算复杂性：算法模型、渐近复杂度、困难问题与安全归约语言。

## 2. 知识地图

完整依赖图与阅读路径见 [[01-数学基础/知识地图|数学基础知识地图]]。

核心依赖关系如下：

```text
整数与带余除法
  -> 模运算与同余
     -> 最大公因数 / Bézout 等式
        -> 扩展欧几里得算法
        -> 模逆元与线性同余
        -> 中国剩余定理
     -> 群
        -> 环与多项式环
           -> 域
              -> 有限域 GF(p^n)
                 -> AES 中的 GF(2^8)
                 -> 素数域上的公钥密码参数
概率与信息论 -> 随机性、统计距离与安全性分析
计算复杂性   -> 困难问题、攻击复杂度与安全归约
```

## 3. 学习顺序

1. 整数、整除、带余除法与最大公因数。
2. 同余、剩余类、模逆元与线性同余方程。
3. 扩展欧几里得算法、欧拉定理、费马小定理与中国剩余定理。
4. 二元运算、群、子群、陪集、循环群与拉格朗日定理。
5. 环、整环、域、多项式环、商环与不可约多项式。
6. 有限域的存在性、元素个数、素域构造与扩域构造。
7. 概率论、信息论与计算复杂性。
8. 再进入 [[03-公钥密码/README|公钥密码]]、[[02-对称密码/README|对称密码]] 和 [[05-密码分析/README|密码分析]] 中的算法与协议。

## 4. 核心概念索引

| 中文术语 | English term | 入口 |
|:---|:---|:---|
| 模运算 | Modular arithmetic | [[01-数学基础/数论/模运算与同余\|模运算与同余]] |
| 同余 | Congruence | [[01-数学基础/数论/模运算与同余\|模运算与同余]] |
| 剩余类 | Residue class | [[01-数学基础/数论/模运算与同余\|模运算与同余]] |
| 最大公因数 | Greatest common divisor | [[01-数学基础/数论/模运算与同余\|模运算与同余]] |
| 模逆元 | Modular inverse | [[01-数学基础/数论/模运算与同余\|模运算与同余]] |
| 欧拉函数 | Euler's totient function | [[01-数学基础/数论/模运算与同余\|模运算与同余]] |
| 中国剩余定理 | Chinese remainder theorem | [[01-数学基础/数论/模运算与同余\|模运算与同余]] |
| 群 | Group | [[01-数学基础/抽象代数与有限域/群环域\|群、环与域]] |
| 环 | Ring | [[01-数学基础/抽象代数与有限域/群环域\|群、环与域]] |
| 域 | Field | [[01-数学基础/抽象代数与有限域/群环域\|群、环与域]] |
| 陪集 | Coset | [[01-数学基础/抽象代数与有限域/群环域\|群、环与域]] |
| 不可约多项式 | Irreducible polynomial | [[01-数学基础/抽象代数与有限域/有限域与GF2^8\|有限域与 GF(2^8)]] |
| 有限域 | Finite field | [[01-数学基础/抽象代数与有限域/有限域与GF2^8\|有限域与 GF(2^8)]] |
| 特征 | Characteristic | [[01-数学基础/抽象代数与有限域/有限域与GF2^8\|有限域与 GF(2^8)]] |
| 概率分布 | Probability distribution | 待建设 |
| 熵 | Entropy | 待建设 |
| 计算复杂性 | Computational complexity | 待建设 |

## 5. 重要算法索引

| 算法 | 用途 | 入口 |
|:---|:---|:---|
| 欧几里得算法 | 计算最大公因数 | [[01-数学基础/数论/模运算与同余#4. 欧几里得与扩展欧几里得算法\|模运算与同余]] |
| 扩展欧几里得算法 | 求 Bézout 系数与模逆元 | [[01-数学基础/数论/模运算与同余#4. 欧几里得与扩展欧几里得算法\|模运算与同余]] |
| 平方-乘法快速幂 | 计算模幂 | [[01-数学基础/数论/模运算与同余#6. 模幂与快速幂\|模运算与同余]] |
| 中国剩余定理构造 | 合并两两互素的同余条件 | [[01-数学基础/数论/模运算与同余#5. 中国剩余定理\|模运算与同余]] |
| GF(2^8) 乘法与 xtime | 有限域字节乘法 | [[01-数学基础/抽象代数与有限域/有限域与GF2^8#4. GF(2^8) 的运算\|有限域与 GF(2^8)]] |
| GF(2^8) 求逆 | 通过幂运算或扩展欧几里得算法求逆 | [[01-数学基础/抽象代数与有限域/有限域与GF2^8#5. 乘法逆元\|有限域与 GF(2^8)]] |
| Miller–Rabin 素性测试 | 生成与验证素数 | 待建设 |
| 整数分解算法 | 分析 RSA 依赖的分解问题 | 待建设 |
| 离散对数算法 | 分析离散对数族问题 | 待建设 |
| 有限域多项式分解 | 构造和计算有限域 | 待建设 |

## 6. 参考教材

1. Victor Shoup. *A Computational Introduction to Number Theory and Algebra*. 2nd ed. Cambridge University Press, 2008. 作者官方页面与 PDF：[shoup.net/ntb](https://shoup.net/ntb/)。
2. Jeffrey Hoffstein, Jill Pipher, Joseph H. Silverman. *An Introduction to Mathematical Cryptography*. 2nd ed. Springer, 2014. [DOI: 10.1007/978-1-4939-1711-2](https://doi.org/10.1007/978-1-4939-1711-2)。
3. Jonathan Katz, Yehuda Lindell. *Introduction to Modern Cryptography*. 3rd ed. Chapman and Hall/CRC, 2020. [DOI: 10.1201/9781351133036](https://doi.org/10.1201/9781351133036)。
4. Rudolf Lidl, Harald Niederreiter. *Finite Fields*. 2nd ed. Cambridge University Press, 1996. [DOI: 10.1017/CBO9780511525926](https://doi.org/10.1017/CBO9780511525926)。
5. Dan Boneh, Victor Shoup. *A Graduate Course in Applied Cryptography*. Version 0.6, January 2023. [官方目录与 PDF](https://toc.cryptobook.us/)。

## 7. 权威资料来源

- NIST. *FIPS 197: Advanced Encryption Standard (AES)*. Published 2001-11-26; updated 2023-05-09. 重点：§§4.1–4.4。 [官方页面](https://csrc.nist.gov/pubs/fips/197/final) · [官方 PDF](https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.197-upd1.pdf)。
- IETF. *RFC 8017: PKCS #1: RSA Cryptography Specifications Version 2.2*. November 2016. [官方文本](https://www.rfc-editor.org/rfc/rfc8017)。
- Victor Shoup 官方第二版 PDF：Chapters 1–4、6–7、16–20。 [官方 PDF](https://shoup.net/ntb/ntb-v2.pdf)。
- Dan Boneh, Victor Shoup 官方在线书稿：Appendix A Basic number theory、Appendix B Basic probability theory、Appendix C Basic complexity theory。 [官方页面](https://toc.cryptobook.us/)。

## 正式文章

- [[01-数学基础/数论/模运算与同余|模运算与同余]]
- [[01-数学基础/抽象代数与有限域/群环域|群、环与域]]
- [[01-数学基础/抽象代数与有限域/有限域与GF2^8|有限域与 GF(2^8)]]

## 二级子模块

- [[01-数学基础/数论/README|数论]]
- [[01-数学基础/抽象代数与有限域/README|抽象代数与有限域]]
- [[01-数学基础/概率论与信息论/README|概率论与信息论]]
- [[01-数学基础/计算复杂性/README|计算复杂性]]

## 编写入口

- 新建文章：[[90-模板/知识文章模板|知识文章模板]]
- 知识地图：[[01-数学基础/知识地图|数学基础知识地图]]
- 返回：[[Index|知识体系导航]]
