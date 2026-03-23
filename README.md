# Gold Price CLI

一个终端小工具，用公开数据抓取：

- 伦敦金价，单位 `美元/盎司`
- 美元兑人民币汇率，单位 `USD/CNY`

然后按公式换算出：

`人民币/克 = 美元/盎司 × USD/CNY ÷ 31.1034768`

## 运行

单次查询：

```bash
python3 -m gold_price
```

手动输入美元价格并换算成人民币：

```bash
python3 -m gold_price --usd 4201.60
```

手动输入人民币价格并反向换算成美元：

```bash
python3 -m gold_price --cny 933.16
```

持续刷新：

```bash
python3 -m gold_price --watch
```

自定义刷新节奏：

```bash
python3 -m gold_price --watch --interval 5 --gold-refresh 5 --fx-refresh 3600
```

## 输出

程序默认输出：

```text
伦敦金价：4219.40 美元/盎司 -> 934.92 元/克
```

手动换算输出示例：

```text
伦敦金换算：4201.60 美元/盎司 -> 933.16 元/克
伦敦金换算：933.16 元/克 -> 4201.60 美元/盎司
```

## 数据源

- 金价：`https://api.gold-api.com/price/XAU`
- 汇率主源：`https://open.er-api.com/v6/latest/USD`
- 汇率备用源：`https://api.frankfurter.app/latest?from=USD&to=CNY`

说明：

- 金价源是秒级更新的实时接口。
- 默认汇率源属于公开免密钥接口，更新频率通常低于金价，不适合做高频外汇交易用途。

## 测试

```bash
python3 -m unittest discover -s tests -v
```
