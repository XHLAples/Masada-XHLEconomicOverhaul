# XHL经济大修（XHLEconomicOverhaul）注意事项

> 本文件是 `C:\SW\Work\Masada\XHLEconomicOverhaul\` 的模组专属记录；通用环境、工具链与发布规范见 `..\注意事项-通用.md`。完整公式说明以仓库 `README.md` 为准，本文件记录对话中确定的设计决策、数据、历史与坑位。

## 1. 身份、目录与仓库

- **Mod ID**：`XHLEconomicOverhaul`
- **中文名**：`XHL经济大修`；**英文名**：`XHL Economic Overhaul`
- **容器 stem**：`Masada-Windows_XHLEconomicOverhaul_1_P`（发布包根目录三件套：`.pak/.utoc/.ucas`）
- **容器标识**：`retoc info` → `container_id: FIoContainerId(212f6c37dca5e2ad)`；ContainerHeader chunk `ade2a5dc376c2f2100000006`；Mod Manager PackInspector 显示 `ContainerId=ade2a5dc376c2f21`
- **优先级**：`99`（高于中文包 DescrZH 80、ItemNamesZH 90）；类型 `pak`；作者 `XHLAples`；依赖 `[]`；无 DLL/Lua 运行依赖
- **仓库**：https://github.com/XHLAples/Masada-XHLEconomicOverhaul （Public；本地目录已从 `C:\SW\Work\MasadaPriceMod` 迁移为 `C:\SW\Work\Masada\XHLEconomicOverhaul`）
- **当前版本**：`1.2.1`，适配 **Build 27496805**（UE 5.9）；v1.2.1 发布提交 `7a1a0df feat: adopt 20/20/20 fuel stacks and density-based compression`，tag `v1.2.1`
- **历史版本**：
  - `v1.1.0`：commit `d6302fd`，Build 27304004，首次公开投稿版本，Release 附件 `XHLEconomicOverhaul-1.1.0-b27304004.zip`，SHA-256 `d6c7a135892e61676e904b1008f6ee4d85133db4fbb74625025656debaad683b`
  - `v1.2.0`：commit `c424659`，Build 27496805，适配更新，Release 附件 `XHLEconomicOverhaul-1.2.0-b27496805.zip`，SHA-256 `155714a044d0aaba3d968de033517e5b4edd805351ca1c0371d81d9919178291`
  - `v1.2.1`：commit `7a1a0df`，Build 27496805，燃料改为 20/20/20 + 单件单格密度压缩；Release 附件 `XHLEconomicOverhaul-1.2.1-b27496805.zip`，SHA-256 `7c861c3bd977ca168b2c3f015b14f0394f495f67f282b3428fb3a238a618cbb4`；**只提交/发布到自己的仓库，未更新 Masada-Mods 投稿**
- **Masada-Mods PR #1**：`nvbinbin/Masada-Mods#1` 仍处于 open（fork 分支 `XHLAples:submission/XHLEconomicOverhaul`，head `49084af447ca8e1cf7a81b430dfe81b477aaec7b`），内容停留在 **1.2.0** 的 `submissions/XHLEconomicOverhaul.json`；**除非用户明确要求，不要更新/投稿 PR**。
- **最终交付位置**：
  - 本地导入包：`dist\XHLEconomicOverhaul.zip`（含 `XHLEconomicOverhaul.pak/.utoc/.ucas` + `modinfo.json`）
  - 三件套发布包：`dist\XHLEconomicOverhaul-1.2.1-b27496805.zip`
  - 校验/价格/赏金快照：`reports\`；本地工具与临时数据：`_tools\`（不纳入 Git）

## 2. 当前构建状态（v1.2.1 / Build 27496805）

- 合并容器：**52 个包 + 1 个 ContainerHeader = 53 chunks**
  - 32 张 `ItemNamesZH_4_P` 物品/蓝图表
  - 6 张 `DescrZH_3_P` 舰船/EscapePod 表（与物品表重叠 18 张，已同步同一份字节）
  - 14 张赏金相关基础表（`DT_Squads_*` + `DT_Encampments_Sulaki`）
- PackInspector：ContainerId `ade2a5dc376c2f21`，Resources **53**（52 包 + marker `manifest.txt`），Warning 为空
- CUE4Parse 回读：**635 项检查，0 处不匹配**
- 更新数据规模：物品/蓝图 244 行、30 张表；舰船 31 艘、5 张表；赏金 120 行、14 张表；`price_table.csv` 755 行
- `reports\validation_csharp.txt` 第一行应为 `checks=635 mismatches=0`
- `reports\summary.json` 当前关键常数：`fuel_stack = {Small:20, Medium:20, Large:20}`；`fuel_compress = {ref_density:2000.0, slope:0.2}`

## 3. 构建与发布脚本

- **`build_mod.py`**
  - 输入：`_tools\MasadaTools\reports\` 下的 `items.json`、`ships.json`、`trades.json`、`bounty_tables.json`、`asteroids.json`、`asteroid_belts.json`、`catalog_meta.json`（由 MasadaProbe 生成）。
  - 输出：`work_items\`（ItemNames 容器副本打物品/蓝图表）、`work_ships\`（DescrZH 容器副本打舰船表并同步 18 张重叠物品表）、`work_merged\`（合并 + 赏金 raw 补丁）、`build\Masada-Windows_XHLEconomicOverhaul_1_P.utoc/.ucas`，以及 `reports\` 全套快照。
  - 原始字节补丁：通过 `Weight+BaseValue` 或 `GridWidth/GridHeight+BaseValue` 模式定位行偏移，校验当前值与旧报告一致；`TechLevelPrices` 按 `<f` 偏移写入（每项 12 字节）；`MaxStackSize` 位于价格后；写后校验 `actual_diffs ⊆ expected_diffs`。
  - 赏金补丁：`retoc list --path <base utoc>` 找 `ExportBundleData` chunk 路径，从 `raw_base\Masada\Content\_Game\Data\Squads\...` 读取 raw uasset，按 `<ii` 搜索 `(BountyRewardMin, BountyRewardMax)` 原值并替换为新值（`Min`/`Max` 同对多行共用相同新值，因为分段函数只依赖原值）。
  - 容器打包：`pack_unique` 两遍 `retoc pack-raw`，第一遍解析容器 ID 并改写 ContainerHeader chunk 名/内容，第二遍生成 TOC 与 header 一致的容器。
  - 当前 `ORE_ASTEROID` 仅作为基线校验：`load_ore_asteroid()` 从新 dump 推导难度和三区域混合矿带权重并与基线比对，若更新改变矿价输入会抛异常——需要先确认是否调整定价基线再更新。
- **`package.py`**
  - 用 `repak` 打包 marker `.pak`（`Masada/Content/Mods/XHLEconomicOverhaul/manifest.txt`）。
  - 生成 `dist\XHLEconomicOverhaul.zip`（本地导入包，含 `modinfo.json`，version/build 来自 `MOD["meta"]`）。
  - 生成 `dist\XHLEconomicOverhaul-<version>-b<build>.zip`（根目录仅三件套，无 `modinfo.json`）；脚本日志里称其为 `wrote submission`，但用户已明确 v1.2.1 **不投稿**，只是固定版本发布 ZIP。
  - 写 `dist\SHA256SUMS.txt`；改版本后必须重新 `package.py` 并核对 SHA。
- **重建/校验命令顺序**：
  1. `python -X utf8 C:\SW\Work\Masada\XHLEconomicOverhaul\build_mod.py`
  2. `python -X utf8 _tools\analysis\prepare_test_paks.py`（清空 `test_paks`，复制当前 `BasePaks` + 新 `build` 容器）
  3. `dotnet run --project _tools\MasadaProbe\MasadaProbe.csproj -c Release`（校验 expected_values，输出 `reports\validation_csharp.txt`）
  4. `retoc verify/info/list`（新 `build\...utoc`）
  5. `python -X utf8 package.py`
  6. 用管理器 `PackInspector.Read` 校验发布 ZIP 解压出的三件套（提取到 `_tools\analysis\packinspector_check` 再反射调用；`Resources=53`，`Warning` 空）
- **MasadaProbe**：`_tools\MasadaProbe\Program.cs` 本地路径已改为 `C:\SW\Work\Masada\XHLEconomicOverhaul`；包含 `--dump-game-data`、`--dump-bounty`、`--inspect-pkg`、`--find-rows` 与默认回读校验；**必须用 `EGame.GAME_UE5_9`**。
- **`_tools\MasadaTools`** 关键内容：`retoc\retoc.exe`、`repak\repak.exe`、`usmapgen.exe`、`Masada.usmap`（新 592 KB）、`Masada_b27304004.usmap`（旧 560 KB）、`BasePaks\`（当前 Build 硬链接）、`raw_base\`（赏金/部分基础 raw）、`raw_unpack_itemnames\`（ItemNamesZH_4_P 32 chunks）、`raw_unpack_descrzh\`（DescrZH_3_P 24 chunks）、`reports\`（新 dump）、`reports_b27304004\`（旧版报告）、`*_b27304004\` 旧 raw 备份、`zh_v2\` 中文容器 staging。
- **探针源码**：`probe\XHLEconProbe\Scripts\main.lua` 与 `README.md`（当前仓库版本 3.0.3，一次性诊断；F9 抓当前市场 UI，启动 dump 类/函数/属性列表，不连续扫描）。实机安装目录 `Windows\Masada\Binaries\Win64\ue4ss\Mods\XHLEconProbe\`（最后实机安装的是 3.0.2 系列；日志 `diag.log`、旧 `probe.log` 4MB、`diag_first_try.log`、`diag_second_try.log` 都在 Scripts 下）。不要再写高频全站扫描探针，会造成卡顿。

## 4. 最终定价规则（v1.2.1）

> 以下常数均已固化在 `build_mod.py`；修改前确认用户意图。所有最终价格 `round(..., ROUND_HALF_UP)` 到整数，float32 存储（`rh()` 用 float32 回读校正）。

### 4.1 矿石（12 种）

```text
采矿工时费 = W_mine × D ÷ (D_ref × E_mine) = 500 × D ÷ 150
单件占用 v = GridW × GridH ÷ MaxStackSize
单件重量 w = Weight
运输复杂度 L = 0.5 × (v ÷ 0.04) + 0.5 × (w ÷ 25)
运输修正 r_transport = clamp(10% × (L − 1), −20%, +50%)
区域刷新均值 A = (w_Aramat + w_Exodus + w_Harra) ÷ (3 × 100)；Ice 无权重约定 A = 1
刷新稀缺系数 R = min(10, sqrt(1 ÷ A))
刷新稀缺修正 r_rarity = 100% × (R − 1)
P_ore = round((50 + 采矿工时费) × (1 + r_transport) × (1 + r_rarity))
```

- 常量：`P0=50`、`W_mine=500`、`D_ref=100`、`E_mine=1.5`、`v_ref=0.04`、`w_ref=25`、`θ_v=θ_w=0.5`、`s_T=10%`、`s_R=100%`、`R_cap=10`。
- 矿石不叠加产品级别/科技/阵营修正；只保留开采劳动、运输、刷新稀缺三项。
- 当前新价：Tratinite 149、Blumanite 2179、Salican 476、Galumite 12405、Hebalinazumtharain 15858、Rokannite 2979、Ice 122、Bastal 383、Corund 719、Dexalate 306、Vulspar 6471、Hephite 6329。
- 开采难度/刷新权重来自 `DT_Asteroids` / `DT_AsteroidBelt`（三区域混合矿带 `Belt_Mixed_{Aramat,Exodus,Harra}_Small`）；Build 27496805 与旧版一致。

### 4.2 制造产品（模块、炮塔、燃料、可部署物）

```text
材料成本 = Σ(对应科技配方数量 × 矿石新价)
建造工时费 = BuildPointCost × (W_craft0 ÷ V_ref) = BP × 5
核心成本 = 材料成本 + 建造工时费
空间修正 r_space = clamp(5% × (GridW × GridH ÷ MaxStackSize − 1), −20%, +100%)
模块/炮塔各科技价格 = round(核心成本 × (1+r_space) × (1+r_level) × (1+r_tech) × m_faction)
```

- 常量：`V_ref=10`、`W_craft0=50`（`w_bp=5`）、`s_S=5%`（clamp −20%～+100%）。
- **级别修正**（`s_L=10%` 每级）：
  - 舰船/受限模块：Fighter 1、Corvette 2、Frigate 3、Cruiser 4、Capital 5，`r_level=10%×(L−1)`；受限模块取 `AllowedSizeClasses` 最高舰级。
  - 通用模块（`AllowedSizeClasses` 为空，如无尺寸限制模块）：固定 `+5%`（原按槽位×舰级频率加权平均取整）。
  - 炮塔尺寸级别：Small 1.5、Medium 2.5、Large 3.5、Huge 4.5，`r_level=10%×(L−1)`。
- **科技修正**（T1～T6）：`15% / 30% / 50% / 110% / 170% / 200%`；T1 写入 `BaseValue`，T2～T6 写入 `TechLevelPrices`（共 6 项，T1 等于 BaseValue）。
- **模块/炮塔元数据来源（Build 27496805 起）**：`_tools\MasadaTools\reports\catalog_meta.json`（MasadaProbe 从 `DT_Modules_*` / `DT_Turrets_*` 的 `ItemDataLink`、`AllowedSizeClasses`、`Category`、`TurretSize` 生成，103 行）。旧版曾读 `ue4ss\Mods\MasadaSquad\Scripts\catalog.lua`，该目录在更新后已消失，**不要恢复该依赖**。
- **燃料（v1.2.1 最终规则，与旧版差异最大）**：
  - 堆叠：**Small 20 / Medium 20 / Large 20**。Build 27496805 原版为 Small 20 / Medium 20 / Large 10；v1.2.1 只把 Large 的 `MaxStackSize` 10→20（`DT_Items` 中 4 字节补丁），Small/Medium 不改。
  - 压缩率按**单件单格燃料密度**（与堆叠无关）：
    ```text
    单件单格燃料量 = FuelAmount ÷ (GridW × GridH)
    压缩比 C = 单件单格燃料量 ÷ 2,000
    燃料压缩修正 r_compress = 20% × (C − 1)
    燃料价格 = round(核心成本 × (1 + r_space) × (1 + r_compress) × m_faction)
    ```
    `r_space` 仍使用实际 `MaxStackSize`（20/20/20）。
  - 结果：Small 堆叠 20、单格携行 40,000、C=1.00、r_compress=0%、r_space=−4.75%、**1366**（单位 0.683）；Medium 堆叠 20、单格 50,000、C=1.25、+5%、−4.00%、**4584**（单位 0.4584）；Large 堆叠 20、单格 111,111、C=2.7778、+35.56%、−2.75%、**19593**（单位 0.3919）。三张燃料蓝图随目标价 ×10：**13660 / 45840 / 195930**。
  - 约束：所有可携带燃料单位价格必须高于站内加油基础价 `0.33333`（满声望折后约 `0.25`）；拒绝统一价格下限，用压缩修正保持差异；保持单位价 Small > Medium > Large、单格携行量 Small < Medium < Large（1 : 1.25 : 2.78）。
  - 历史：v1.1.0/v1.2.0 时三种堆叠统一为 10（Small/Medium/Large = 10/10/10），压缩比按 `FuelAmount × stack ÷ cells ÷ 20,000`，价格 1370/4632/20046；v1.2.0 适配更新时曾沿用 10/10/10；v1.2.1 按用户讨论后改为 20/20/20 + 单件密度口径（过程中评估过 20/20/10、20/15/10、20/18/10 等，最终选 Large 20）。
- **可部署物**：单级价格，不乘级别/科技/压缩修正，只乘空间修正和阵营倍率（2 行：Cruise Bubble、Cruise Bubble Small）。

### 4.3 阵营与蓝图

- **阵营划分**（Build 27496805 不变）：
  - 真特色 `m_true = 120%`：单一阵营交易表独占的 8 艘 Saidar/Sulaki 舰船及其 8 张舰船蓝图。
  - 广义特色 `m_broad = 110%`：4 艘 Inari 舰船及其 4 张蓝图；6 件受限武器（`Item_Railgun_Medium`、`Item_Turret_Railgun_Large`、`Item_Turret_Small_Railgun`、`Item_PulseCannon_Medium`、`Item_Turret_PulseCannon_Large`、`Item_Turret_Small_PulseCannon`）及其 6 张蓝图。
  - 其余 `m_generic = 100%`。
- 产品本体的最终价已含阵营倍率（燃料/模块/炮塔/可部署物均乘 `m_faction`）；蓝图直接用目标物品已含阵营倍率的 T1 最终价，避免重复乘倍率。
- 蓝图倍数：通用 `10×` 目标最终价；广义 `11×`；真特色 `12×`（等效基础价 10 / 12.1 / 14.4 倍）。
- 目标链接字段：`BlueprintItemLink.RowName`（物品/模块/炮塔/燃料）或 `BlueprintShipLink.RowName`（舰船）；`Blueprint_Ship_Fighter_Crab` 测试蓝图跳过。

### 4.4 舰船

```text
材料成本 = Σ(ShipData.BuildCost 数量 × 矿石新价)
建造工时费 = BuildPointCost × 5
舰船价格 = round((材料成本 + 建造工时费) × (1 + 10% × (SizeClass级别 − 1)) × m_faction)
```

- 舰级：Fighter 1 / Corvette 2 / Frigate 3 / Cruiser 4 / Capital 5。
- 只处理有正价且有 `BuildCost` 的 31 艘船（5 张表：`DT_Ship_Stats_Capitals/Corvettes/Cruisers/Fighters/Frigates`）；零价舰船、逃生舱、空间站、货柜、部署物、Station 等保持原价。
- **取消舰船独立机库/空间修正**，不叠科技修正；`ShipData.Price` 写入新价。

### 4.5 赏金（方案 A，构建时动态读取所有赏金表）

```text
v ≤ 100,000：out = v × 1.75
100,000 < v ≤ 500,000：out = 175,000 + (v − 100,000) × 1.45
v > 500,000：out = 755,000 + (v − 500,000) × 1.30
新赏金 = round_to_1000(out)（四舍五入到 1000）
```

- Build 27496805 当前为 **14 张表、120 行**（旧 Build 27304004 为 11 张、67 行）；新增表：`DT_Squads_Aramat_Saidar`、`DT_Squads_Exodus_Saidar`、`DT_Squads_Harra_Drones`；多个小队表行名重排/扩充（旧行名被删除，全部按新表动态处理）。
- 赏金表实际位置：`Masada/Content/_Game/Data/Squads/Aramat|Exodus|Harra/DT_Squads_*.uasset` 与 `Data/Squads/Encampments/DT_Encampments_Sulaki.uasset`。注意新版还有 `Data/Encampments/DT_Encampments_Sulaki.uasset`，那是营地定义表（LeaderSquad/SquadPool 等），**不含** bounty 奖励字段，不能拿来替换。
- 只改 `BountyRewardMin` / `BountyRewardMax` 两个 int 字段；**不改** `BountyBlueprintRewardChance=0.5`、`OutpostBountyBlueprintRewardChance=0.5`、`BountyChance`、掉落表、动态赏金池参数。
- 只处理 `BountyRewardMin/Max > 0` 的行（`--dump-bounty` 过滤；表内还有奖励为 0 的行保持原样）。

### 4.6 明确不修改的内容

- 非制造、非蓝图物品：`Item_Credits`、`Item_Commodities`、`Item_Food_Supplies`、`Item_Precious_Ingots`、`Item_DogTag`、`Item_DataLog_Bounty`、`Item_DataLog_BatoomasJournal`、`Item_Captain_Test`、`Item_Small_Testing_Afterburner`。
- 6 个 Spinal 炮塔：`Item_Spinal_Sulaki_Frigate_Mataka`、`Item_Spinal_Saidar_Fighter_Bomber`、`Item_Spinal_Bedulin_Cruiser_Samum`、`Item_Spinal_Orunai_Fighter_Tiller`、`Item_Spinal_Bedulin_Corvette_Amil`、`Item_Spinal_Orunai_Fighter_Hound`。
- 测试蓝图 `Blueprint_Ship_Fighter_Crab`；零价舰船/非卖品舰船。
- 站点市场存档缓存 `StationItemPrice.BasePriceCredits`（运行期缓存，不直接补丁存档）。
- **船长雇佣价格**：用户明确“先不调整，因为还没有玩到后期高级船/高级船长阶段”；虽然 v1.2.0 调查完成，暂不修改 `CaptainHirePricePerSkillLevel=10`、`CaptainHirePriceExponent=1.85`。
- **市场规则**：用户明确不设硬上限；希望“上游产品价格影响下游产品”，暂未改市场动态参数/交易税/站内服务费。
- **Crewmen 新货架物品**：Build 27496805 `DT_Trade_*` 的 `ItemLoadout` 新增 Crewmen 组，引用 `Item_Crewmen_Orunai/Bedulin/Kinu/Sadarian`；但全量扫描 `_Game/Data/` 150 张 DataTable 未发现这些物品的独立 `ItemData` 行（`DT_Items` 仍只有 8 行基础商品）。它们不属于制造/蓝图物品，**不要伪造行**，当前保持不修改。

## 5. Build 27496805（游戏 2.0.0 / UE 5.9）更新记录

- 物品/蓝图：34 张表、260 行；所有 `BaseValue`、`BuildCost`、`BuildPointCost`、`TechLevel*`、Grid/Weight 等均与旧版一致；仅 `Item_Fuel_Medium.MaxStackSize` 10→20、`Item_Fuel_Large.MaxStackSize` 5→10（`Item_Fuel_Small` 保持 20）。v1.2.1 将三者统一为 20/20/20。
- 舰船：`ships.json` 从 43 行增至 56 行，多出的 13 行是 `Data/Ships/Target_Prio/DT_TargetPrio_Roles`（角色 AI 优先级表），不是舰船；31 艘正价船的 `Price`、`BuildCost`、`BuildPointCost`、`SizeClass` 未变。非价格变化：FleetPoints 新增、NoFuelRechargeMultiplier 0.25→0.1、SFX 换名、`Figher_Orunai_LightWorker_Tiller` 的 `BuildableModuleSizeClasses`/`BuildableTurretSizes` 清空且 `bCanBuildFuel` true→false、部分船 `DockingPointCapacity` 调整。
- 交易表：6 张表 7 行；新增 Crewmen 货架组（见上）；巡洋舰上架 `Probability` 上调（Alukar/Generic/Inari）；`CaptainRecruits` 条目新增 `OwnShipPercent=50` 与 `SkillCurve` 字段（影响舰长生成技能分布，非价格参数）；`ShipsForSale` 船价/库存区间未变。
- 赏金：11 表 67 行 → 14 表 120 行，新增 3 表并重排/增删小队行；所有旧表行名集合也发生变化（如 `Squad_Tier3_Warband_*`、Boss 行等），必须以新版 dump 为准。
- 模块/炮塔表：`DT_Modules_*` 5 表 59 行、`DT_Turrets_*` 7 表 44 行；与旧版价格相关数据无变化；`catalog_meta.json` 与旧 `catalog.lua` 解析出的 `moduleSizes`/`turretSize` 语义逐项核对一致（price_table 旧 note 0 不匹配）。
- 小行星：`DT_Asteroids` 12 种矿石（另有 Wreckage 无 OreItem）的 `MiningDifficulty` 与旧版一致；`DT_AsteroidBelt` 三区域混合矿带（Small/Medium/Large 权重相同）各矿石权重与旧版基线一致（Ice 按约定无权重）。
- `BP_MasadaGameInstance` CDO：Build 27496805 的 CUE4Parse dump 为 301 个属性，许多旧版 CDO 上的经济字段（Market* 若干、Trader*、bounty 池等）不再序列化在 BP CDO 中，疑似迁移到 C++ 原生默认值；当前 CDO 仍可读到：`MarketTickInterval=60`、`MarketPriceSpread=2.5`、`MarketDriftMaxPercent=3.14`、`MarketImpactCreditsPerPercent=100000`、`MarketDestructionImpactMultiplier=0.1`、`StationRefuelCostPerFuel=0.33333`、`StationRepairCostPerHP=0.33333`、`CaptainHirePricePerSkillLevel=10`、`CaptainHirePriceExponent=1.85`、`BountyBlueprintRewardChance=0.5`、`OutpostBountyBlueprintRewardChance=0.5`、`StandingGainPerBountyCredit=0.0001` 等；旧版运行时探针记录的原生默认值见下文。

## 6. 经济系统调查与探针数据（历史参考）

### 6.1 原生参数（旧版 27304004 运行时 `probe.log` 的 `GIPARAMS`）

`MarketTickInterval=60`、`MarketPriceSpread=2.5`、`MarketPriceStdDevPercent=35`、`MarketTierGapMinPercent=10`、`MarketTierGapMaxPercent=50`、`MarketDriftMaxPercent=3.14`、`MarketRecoveryPercent=0.5`、`MarketImpactCreditsPerPercent=100000`、`MarketImpactMaxPerUnitPercent=10`、`MarketStockImpactMultiplierMin=1`、`MarketStockImpactMultiplierMax=2`、`bMarketNpcSalesMovePrices=true`、`MarketDestructionImpactMultiplier=0.1`、`MarketUnrecoveredSalvageImpactMultiplier=1`、`MarketModuleSalvageImpactMultiplier=1`、买入税 0/0（min/max standing）、卖出税 12%/0%、`StationRefuelCostPerFuel=0.33333`、`StationRepairCostPerHP=0.33333`、`StationServiceStandingBonusRatio=0.25`、`bStationServiceDebtEnabled=false`、`bMarketStockLimited=true`、`MarketRestockPercent=3`、`MarketGeneralStoreStockUnits=20`、`MarketShipStockUnits=1`、`MarketUnlistedStockUnits=0`、`MarketGeneralStoreTechTiers=3`、`bMarketPriceHistory=true`、`TraderBuyMaxPriceRatio=0.85`、`TraderMinProfitPercent=10`、`TraderStaleLotStops=5`、`CaptainHirePricePerSkillLevel=10`、`CaptainHirePriceExponent=1.85`、`BountyBlueprintRewardChance=0.5`、`OutpostBountyBlueprintRewardChance=0.5`、`BountyPoolBalanceStrength=1`、`BountyPoolBalanceMaxBoost=10`、`bDynamicBountiesEnabled=true`、`LossBountyRatio=1`、`StandingGainPerBountyCredit=0.0001`。这些是 27304004 的实测值，27496805 未重新跑运行时探针确认迁移后的原生值。

### 6.2 市场采样与 UI 诊断

- 旧 4 MB `probe.log`（60 轮/12 次存档/1,215 站点摘要/15,084 矿石明细/3,771 燃料明细）显示 `PriceBp` 范围 `4000..25000`，矿石最高 `25000`（+150%），约 9.9% 矿石记录 `>20000`；燃料 `PriceBp` 5049..25000；站点 `ItemStates` 每站约 785～1,162 条（中位 1,113）；站内现金 43,645～4,892,186（中位 1,294,147）；`Save_StationMarkets.ItemStates` 中 `ship_n=0`（舰船动态价格存储位置未定位）。
- UI 实测（Taraki 站，Inari，中立声望 24）：舰船 Tanto 基准 21275、买入 20004（−6%）、卖出 19090、价差 914/4.6%、库存 8；炮塔 GravityProjector Small 基准 16776、买入 21620（+29%）、卖出 20632、库存 7；矿石 Bastal 基准 383、买入 936（+144%）、卖出 894、库存 138；站内现金 1,339,184→1,333,196；玩家信用点 1,131,909。证明舰船也参与动态市场。
- UI 结构：`StationWidget.MarketPanel` 是 `WBP_StationMarket_C`（`StationMarketWidget`）；`MarketWindow` 只是 `MasadaBorder`；`ItemList` 是 `MasadaScrollBox`，直接子控件为最多 40 个 `WBP_MarketListRow_C`；字段：`MarketPanel.BuyPriceText`、`SellPriceText`、`SelectedItemNameText/PathText/DescriptionText`、`StockText`、`SpreadText`、`TaxText`、`TrendText`、`VsBaseText`、`HighLowText`；`DataToggleLabel` 显示当前页签。`MarketHistorySubsystem` 未暴露 UFunction/Property。`StationWidget`（`WBP_Station_C`）有 `OnTradeClicked`、`OnBountyClicked`、`OnBuyGridSpaceClicked`、`OnRefuelAllClicked` 等。
- 探针机制发现的问题：高频探针每次在主线程遍历 21 站 ×1160 商品，每 30 秒约 4.8 万次属性访问，每分钟 483 行逐行 `open/write/close`，导致周期性长卡顿和 4MB+ 日志；现已改为只读一次性诊断 v3.0.3（启动 dump 类/UFunction/属性，打开市场自动抓一次，F9 抓当前界面，少量读取）。UE4SS Lua 不要多线程访问 UObject。

### 6.3 船长与赏金调查结论

- 船长价格是**一次性签约费**，无工资/维护费（exe 无 Salary/Wage/Upkeep 字段）；技能定价公式约为 `10 × 总技能等级^1.85`（`bSkillBasedHirePrice=true`）。普通招募技能范围：Fighter 40～74、Corvette 90～119、Frigate 127～163、Cruiser 144～200、精英 218～531；另有固定 `HirePrice`/`PriceVariationPercent` 与 1800 秒补员。平滑可改用更低指数（约 1.2～1.3）+ 重算单技能系数，但**用户决定暂缓**。
- 赏金确认采用方案 A（连续分段放大信用点，不改蓝图奖励概率/掉落/动态赏金池）。原始赏金范围 20,000～12,000,000；v1.2.1 仍为同一分段函数，只是新表 14/120 行动态读取。

### 6.4 市场倒挂与定价缓冲（调查结论，供后续参考）

- 原版所有舰船 `ShipData.Price ≈ 建造成本×1.30`，矿石市场一涨 +30% 就会倒挂；新定价下船价/原材料成本：Fighter 1.59～2.33×、Corvette 1.77～2.41×、Frigate 1.68～2.17×、Cruiser 1.42～1.55×、Capital 1.44×（Nashak），即矿石单独涨 +42%～+141%（按船型）才会倒挂；但矿石大涨同时船价下跌或 T1 成品低缓冲（最低约 1.23×）仍可能倒挂。当时用户决定不改市场规则、继续调查原因（上游价格传导）；目前未加硬上限/未改动态市场参数。
- 旧版 `CategoryPriceModifiers`/`TechLevelPriceModifiers`/`ItemPriceOverrides` 在 7 张 TradeData 表全空；`StationItemPrice.BasePriceCredits` 是存档缓存，旧存档站点可能保留旧基准价，需要新市场/新档或刷新。

## 7. 踩过的坑与维护检查清单

- **路径迁移**：`MasadaPriceMod` 已迁移到 `C:\SW\Work\Masada\XHLEconomicOverhaul`；本地 `_tools\MasadaProbe\Program.cs` 与 `_tools\analysis\prepare_test_paks.py` 等脚本中的绝对路径已同步更新。若再移动目录，先全局搜索旧路径并同步更新。
- **`catalog.lua` 已不可用**：更新后 `MasadaSquad` Mod 目录不在；`build_mod.py` 已改为读 `_tools\MasadaTools\reports\catalog_meta.json`。如果 `catalog_meta.json` 不存在，先运行 `MasadaProbe --dump-game-data`。
- **`retoc info` 的 `packages` 数字有迷惑性**（多次显示 32，不是合并包数）；以 `retoc list` 的 `ExportBundleData` 数 52 或 PackInspector `Resources=53` 为准。
- **普通/基础容器不可用 `retoc get`**：Oodle 读取会失败；基础资产 raw 用 CUE4Parse `SaveAsset`；`retoc unpack-raw` 只用于小型未压缩容器/自定义容器。
- **官方中文容器文件是 `.disabled` 状态**：复制到 staging 时必须恢复 `.utoc/.ucas/.pak` 同 stem 文件名，否则 retoc 找不到 `.ucas`；`zh_v2` 里保留 27496805 的 staging 副本。
- **构建脚本的 raw 偏移依赖旧值**：`locate_item_rows` 要求新 raw 中当前 `BaseValue/MaxStackSize` 与 reports 一致，否则抛 `mismatch`；游戏更新后必须先刷新 reports/raw 容器再 build。
- **只改 `MaxStackSize` 也要同步 expected_values**：v1.2.1 中 `upd["MaxStack"] = stack_new` 对所有燃料记录（20/20/20），validation 校验三项；Large 的 10→20 是 `DT_Items` chunk 唯一堆叠写入。
- **Build 27496805 中 ShipData dump 混入 `DT_TargetPrio_Roles`**：`ships.json` 有 56 行但正价舰船只应有 31 行/5 张表；写遍历代码时务必按 `Price>0` 且有 `BuildCost` 过滤。
- **赏金 dump 只扫描 `Data/Squads/`**：`DT_Encampments_Sulaki` 只取 `Data/Squads/Encampments/` 下那份；`Data/Encampments/DT_Encampments_Sulaki` 是新营地定义表，无 bounty 字段；`--dump-bounty` 只把有 `BountyRewardMin/Max > 0` 的行写入 `bounty_tables.json`，表内其他行不修改。
- **CUE4Parse 版本与 usmap**：Build 27496805 必须用 `EGame.GAME_UE5_9` + 新 `Masada.usmap`；旧 usmap 备份勿覆盖新文件；`FileUsmapTypeMappingsProvider` 必须显式设置。
- **ZIP/发布**：本地导入 ZIP 含 `modinfo.json`；三件套发布 ZIP 只有根目录三个文件；每次重新 `package.py` 后重新算 SHA 并更新 Release 附件，但不要重复上传同名资产导致 digest 不一致。GitHub 直连推送偶发超时，可用 Python `urllib` + `git credential fill` 拿临时 token 走 API 创建 tag/release/上传资产（不要把 token 写入文件或日志）。
- **投稿状态**：Masada-Mods PR #1 停留在 1.2.0，v1.2.1 未投稿；后续用户若要求投稿，需按通用规范更新 fork 分支 `submissions/XHLEconomicOverhaul.json`（Version/Build/Download/Sha256/SourceRepository/Testing/License 等）并在 PR 中说明改动；不要把内部 `_tools`/探针/日志打包进投稿 ZIP。
- **中文数据来源与许可**：当前三件套容器内的 32 张物品表来自 `ItemNamesZH 1.2.0`（Build 27496805），6 张舰船表来自 `DescrZH 1.2.0`；投稿时 `License` 需写明 `nvbinbin` 来源与授权（旧 1.1.0 文案中的版本号是 ItemNamesZH 1.1.0 / DescrZH 1.1.0）。
- **旧包与存档**：游戏 Paks 里旧 `XHLEconomicOverhaul_*` 等 `.disabled` 文件、旧存档 `经济1.1.0*.sav`、`2.0X1.sav` 等不要误删/覆盖；`StationItemPrice` 缓存需新市场/刷新才更新。
