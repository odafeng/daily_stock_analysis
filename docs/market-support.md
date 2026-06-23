# 市场支持与边界

## 繁体中文报告输出（zh-Hant）

设定 `REPORT_LANGUAGE=zh-Hant` 可让报告输出为台湾繁体中文。

- 分析内容仍以**简体**生成并存入资料库（canonical），决策型别推断、回测、去重、告警等既有逻辑不受影响。
- 转换发生在**输出边界**（OpenCC `s2twp`，含台湾惯用词如 软件→軟體、信息→資訊）：通知推播、Markdown 报告 API、Bot 回复；本地化标签复用简体标签经 OpenCC 转出，不需手工维护繁体词条。
- Web 前端另以 `opencc-js` 在执行期将界面与报告显示文本转繁（输入框/代码不转），故 WebUI 即使后端未设 zh-Hant 也以繁体显示。
- 结构化 JSON API 回应维持简体来源，由前端显示时转换；如需 API 直出繁体，请改用 Markdown 报告端点或参考输出边界扩充。
- 回退：将 `REPORT_LANGUAGE` 改回 `zh` 即恢复简体；`opencc` 未安装时转换自动降级为原文（不影响运行）。

## 台湾个股 suffix-only 支持

支持手动输入台湾股票的 Yahoo Finance 后缀代码，进入既有个股分析、历史保存和基础报告展示链路，与日股/韩股走同一条 `YfinanceFetcher` 路径。

支持格式：

- 上市（TWSE）：`2330.TW`、`2454.TW`
- 上柜（TPEx/OTC）：`6488.TWO`
- ETF 等多位数代码：`00878.TW`（4–6 位数字 + `.TW` / `.TWO`）

约束与边界：

- `.TW` 与 `.TWO` 互不冲突（按 `.` 分割后缀精确匹配）；裸 4–6 位数字仍按既有规则默认落到 A 股语义，需带后缀才识别为台股。
- 台股日线与基础实时/近实时行情只走 `YfinanceFetcher`，不尝试 AkShare、Tushare、Efinance、Pytdx、Baostock 等 A 股专属数据源。
- 基本面复用既有 offshore yfinance 轻量路径；A 股专属资金流、龙虎榜、板块等能力按 `not_supported` 降级。
- 报告 Prompt 已增加台股市场语义（新台币汇率、台湾央行、半导体/电子代工产业链、现行 ±10% 涨跌幅），避免套用 A 股北向资金、龙虎榜、融资融券等概念。
- 交易日历注册 `tw: XTAI / Asia/Taipei`。若本地 `exchange-calendars` 版本缺少对应日历，既有 fail-open/fail-closed 语义保持不变。
- 大盘指数仅提供台湾加权指数（TAIEX，Yahoo `^TWII`）。

不承诺项：

- 不承诺实时行情；Yahoo Finance 数据可能延迟或字段缺失。
- 不承诺完整基本面、行业/板块、市场宽度、涨跌家数或台股大盘复盘。
- 不承诺完整台股全市场股票列表；当前以手动输入 suffix 代码为主，Web 自动补全暂未内置台股种子索引。
- 不补齐 Portfolio 的 TWD 汇率、成本、市值完整口径；相关字段仅放开市场类型以避免前后端校验拒绝。

回滚方式：移除 `tw` 市场识别（`stock_code_utils` / `market_context` / `data_provider/base` / `yfinance_fetcher` / `trading_calendar` / `pipeline` / `market_phase_summary` / `stock_index_loader`）、交易日历注册、API/服务市场枚举中的 `tw`，并删除本文档中的能力声明与 `tests/test_tw_market_support.py`。

## 日本/韩国个股 suffix-only MVP（Issue #1718，Refs #1718）

当前阶段支持手动输入日本、韩国股票的 Yahoo Finance 后缀代码，进入既有个股分析、历史保存和基础报告展示链路。Web 自动补全内置一批常用日股/韩股种子索引，支持按 suffix 代码、中英文名称或常用别名搜索。

支持格式：

- 日本：`7203.T`、`6758.T`
- 韩国 KOSPI：`005930.KS`
- 韩国 KOSDAQ：`035720.KQ`

约束与边界：

- 手动输入裸代码时会先检索本地/远程股票池；若 `005930`、`000660` 等裸码命中 `005930.KS`、`000660.KS` 等日韩条目，则按命中的市场提交分析；若股票池未命中，仍按既有 6 位数字代码规则默认落到 A 股语义。
- 日股/韩股日线和基础实时/近实时行情只走 `YfinanceFetcher`，不尝试 AkShare、Tushare、Efinance、Pytdx、Baostock 等 A 股专属数据源。
- 基本面复用既有 offshore yfinance 轻量路径；A 股专属资金流、龙虎榜、板块等能力按 `not_supported` 降级。
- 报告 Prompt 已增加日股/韩股市场语义，避免套用 A 股涨跌停、北向资金、龙虎榜、融资融券等概念。
- 交易日历注册 `jp: XTKS / Asia/Tokyo` 与 `kr: XKRX / Asia/Seoul`。若本地 `exchange-calendars` 版本缺少对应日历，既有 fail-open/fail-closed 语义保持不变。

不承诺项：

- 不承诺实时行情；Yahoo Finance 数据可能延迟或字段缺失。
- 不承诺完整基本面、行业/板块、市场宽度、涨跌家数或日韩大盘复盘。
- 不承诺完整日韩全市场股票列表；Web 自动补全当前仅覆盖仓内种子索引中的常用标的，未命中时仍可手动输入 suffix 代码。
- 不补齐 Portfolio 的 JPY/KRW 汇率、成本、市值完整口径；相关字段仅放开市场类型以避免前后端校验拒绝。

回滚方式：移除 `jp/kr` 市场识别、交易日历注册、YFinance 路由扩展、Web/API 类型放行、`scripts/stock_index_seeds/` 日韩种子索引，并删除本文档中的能力声明。
