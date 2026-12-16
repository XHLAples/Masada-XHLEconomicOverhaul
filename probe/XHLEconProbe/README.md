# XHLEconProbe

只读经济探针 Lua Mod，用于 Build 27304004 / UE4SS 4.0.0。不会修改游戏数据或存档。

## 安装位置

已复制到游戏目录：

`Windows\Masada\Binaries\Win64\ue4ss\Mods\XHLEconProbe\`

包含 `enabled.txt` 和 `Scripts/main.lua`，启动游戏时由 UE4SS 自动加载。不想启用时删除 `enabled.txt` 即可。

## 日志

写入：

`Windows\Masada\Binaries\Win64\ue4ss\Mods\XHLEconProbe\Scripts\probe.log`

日志行类型：

- `GIPARAMS`：运行时读取的 `MasadaGameInstance` 市场/服务/招募/赏金参数默认值（含原生类默认值）
- `VERIFY`：检查当前生效的燃料价格、Large 燃料堆叠与赏金数值
- `SAVE`：检测到新存档对象
- `SWEEP`：每次扫描的站点数与高波动站点数
- `STATION`：站点市场摘要（现金、商品数、矿/舰船/燃料/其它商品的 `PriceBp` 范围）
- `ITEM`：高波动站点的矿/舰船/燃料明细（`PriceBp`、`BasePriceCredits`、`StockUnits`、`TargetStockUnits`、`PlayerStockUnits` 等）
- `ITEM_TOP`：高波动站点中偏离最大的 8 个其它商品

探针每 30 秒扫描一次；站点摘要最多每 180 秒或 `PriceBp` 变化 ≥300 时记录；高波动站点明细最多每 60 秒记录。
