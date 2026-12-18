# XHLEconProbe

只读经济诊断探针 Lua Mod（3.0.3），用于 Build 27496805 / UE4SS 4.0.0。不会修改游戏数据或存档。

## 安装位置

已复制到游戏目录：

`Windows\Masada\Binaries\Win64\ue4ss\Mods\XHLEconProbe\`

包含 `enabled.txt` 和 `Scripts/main.lua`，启动游戏时由 UE4SS 自动加载。不想启用时删除 `enabled.txt` 即可。

## 使用

1. 启动游戏进入存档；启动时会自动把 `GameInstance`、`MasadaSaveSubsystem`、`MasadaSaveGame`、`MarketHistorySubsystem`、`MasadaGameState` 的 UFunction/属性列表写入 `diag.log`。
2. 进入空间站打开市场窗口（`StationWidget.MarketPanel`，`WBP_StationMarket_C`），会自动抓取一次当前市场 UI。
3. 切到 Ships 标签，**点击一行舰船**让右侧详情/价格刷新，然后按 **F9**；切到 Items/Ore 标签选中商品后再按一次 **F9**。
4. 把 `diag.log` 发给作者分析。

## 日志

写入：

`Windows\Masada\Binaries\Win64\ue4ss\Mods\XHLEconProbe\Scripts\diag.log`

日志行类型：

- `CLASS` / `FUNC` / `FUNC_COUNT`：类与 UFunction 列表
- `PROP_DEF` / `PROP_COUNT`：关键类的属性定义
- `DUMP_START` / `DUMP_END`：一次当前市场 UI 抓取
- `WIDGET` / `WIDGET_TEXT` / `OBJVAL` / `OBJTEXT`：市场窗口字段和文本
- `LIST` / `ENTRY` / `ENTRY_TEXT` / `ENTRY_COUNT` / `LISTITEM`：ItemList 行数据
- `CHILD` / `CHILD_TEXT`：子控件
- `SAVE`：当前存档槽

旧的连续采样 `probe.log` 保留作为历史数据，新诊断日志独立写入 `diag.log`。
