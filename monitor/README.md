# SUUMO 租房监控脚本

每一轮按下面三步执行。所有请求都是只读的 GET 请求，间隔 1.2 秒。

1. 抓取检索结果页：`python3 scrape.py specs.json /tmp/rows.json`
2. 抓取候选房源的详情页：`python3 detail.py urls.json /tmp/details.json`
3. 更新已见清单：`python3 build_state.py YYYY-MM-DD /tmp/rows.json /tmp/details.json ../state/seen_units.json`

- `specs.json`：本轮使用的全部 SUUMO 检索 URL。
- `state/seen_units.json`：已见清单。稳定键为「楼名|楼层|面积|合计月租」。同一套房的每家中介作为一个单独的来源保存，所以不会把不同中介的费用混在一起。
- 需要的网络条件：云环境必须放行 `suumo.jp`。
