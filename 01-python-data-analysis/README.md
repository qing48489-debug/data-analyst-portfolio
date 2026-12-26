# 项目一：电商交易与客户价值分析（Python）

## 项目背景
本项目使用 UCI Machine Learning Repository 发布的 Online Retail 真实交易数据，分析英国线上零售商的销售表现、商品结构和客户价值。数据覆盖 2010-12-01 至 2011-12-09；UCI 页面记录 541,909 条交易明细，数据集许可为 CC BY 4.0。

- 数据来源：[UCI Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail)
- DOI：[10.24432/C5BW33](https://doi.org/10.24432/C5BW33)
- 原始数据不直接提交到 Git 仓库；运行脚本时会从 UCI 下载。

## 业务问题
1. 销售额随时间如何变化？
2. 哪些国家和商品贡献了较多销售额？
3. 客户价值分布如何，能否用 RFM 方法进行分层？
4. 工作日与周末的订单金额是否存在统计差异？（探索性分析，不作因果解释）

## 运行方法
在仓库根目录执行：

```bash
pip install -r requirements.txt
python 01-python-data-analysis/src/analyze.py
```

脚本会下载并解压 UCI 数据，生成清洗后的交易明细、汇总 CSV 和 PNG 图表，保存在本项目的 `outputs/` 目录。

## 清洗口径
- 排除取消订单（InvoiceNo 以 C 开头）。
- 排除 Quantity <= 0 或 UnitPrice <= 0 的记录。
- 排除 CustomerID 缺失的记录（客户分析需要客户标识）。
- 计算销售额：Quantity × UnitPrice，币种为英镑（GBP）。
- 原始数据与清洗数据的行数变化会写入质量报告，避免把清洗结果误当作原始数据规模。

## 统计检验说明
脚本将订单层级的工作日与周末订单金额进行 Welch 独立样本 t 检验。订单金额通常偏态且样本量较大，因此同时输出样本量、均值、中位数和 p 值。显著性不代表业务差异一定重要，也不能推断因果关系。

## 复现与限制
数据时间较早，不能代表当前电商市场；公司业务以礼品零售为主，且包含批发客户。RFM 分层依赖分析窗口与评分规则。报告结论必须以本地实际运行生成的结果为准。