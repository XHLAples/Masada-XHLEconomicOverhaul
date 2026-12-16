# Masada 物价重制 Mod（Build 27304004）

## 安装

只导入一个资源 Mod：

- `dist/MasadaPrice.zip`：单容器合并版，内含全部改动（矿石、模块、炮塔、燃料、可部署物、蓝图 + 舰船 `ShipData.Price`）

优先级设为 `99`，高于现有中文资源包（DescrZH 80、ItemNamesZH 90）。容器编号独立（管理器显示为 `9f5088c970f538a7`），不再与 DescrZH / ItemNamesZH 或其它 Mod 冲突。之前拆分的 `MasadaPriceCore.zip`、`MasadaPriceShips.zip`、`MasadaPriceBundle.zip` 已作废并被替换。

## 计算规则

以下公式中的 `round(x)` 表示四舍五入到整数（ROUND_HALF_UP），结果写入游戏内的 float32 字段；`clamp(x, 下限, 上限)` 表示把 `x` 限制在闭区间内；`min(a, b)` 取较小值。

数据来源：`ItemData`（配方、建造点数、格宽、格高、堆叠、重量、科技等级、分类、链接表）、`ShipData`（舰船建造配方、建造点数、价格、舰级）、`TradeData`（阵营独占关系）、`DT_Asteroids` / `DT_AsteroidBelt`（开采难度、刷新权重）、`ModuleData` / `TurretData`（模块尺寸、炮塔尺寸）。

### 矿石

```text
采矿工时费 C_mine = 采矿工时费率 W_mine × 开采难度 D ÷ 标准效率 Q_mine
标准效率 Q_mine = 基准开采难度 D_ref × 标准采掘效率 E_mine
单件占用 v_ore = 格宽 GridWidth × 格高 GridHeight ÷ 最大堆叠 MaxStackSize
运输复杂度 L_ore = 空间权重 θ_v × (v_ore ÷ 基准占用 v_ref_ore) + 重量权重 θ_w × (单件重量 Weight ÷ 基准重量 w_ref_ore)
运输修正 r_transport = clamp(s_T × (L_ore − 1), r_transport_min, r_transport_max)
区域刷新权重均值 A = (w_Aramat + w_Exodus + w_Harra) ÷ (刷新权重基准 W_belt × 刷新区域数 N_belt)
刷新稀缺系数 R = min(R_cap, sqrt(1 ÷ A))
刷新稀缺修正 r_rarity = s_R × (R − 1)
矿石价格 P_ore = round((保底价格 P0 + C_mine) × (1 + r_transport) × (1 + r_rarity))
```

```text
保底价格 P0 = 50
采矿工时费率 W_mine = 500 信用点/(标准采掘器·秒)
开采难度 D = 小行星表中该矿石对应的难度值（按矿石区分）
基准开采难度 D_ref = 100
标准采掘效率 E_mine = 1.5
标准效率 Q_mine = D_ref × E_mine = 150
空间权重 θ_v = 0.5
重量权重 θ_w = 0.5
基准占用 v_ref_ore = 0.04 格/堆叠
基准重量 w_ref_ore = 25
运输修正系数 s_T = 10%
运输修正下限 r_transport_min = -20%
运输修正上限 r_transport_max = +50%
刷新区域数 N_belt = 3
刷新权重基准 W_belt = 100
刷新权重 w_Aramat、w_Exodus、w_Harra = 三混合矿带 Aramat、Exodus、Harra 中该矿石的相对刷新权重；无权重数据的矿石（如 Ice）A = 1
稀缺修正系数 s_R = 100%
稀缺上限 R_cap = 10
```

矿石不叠加产品级别、科技或阵营修正。新矿石价格：

| 矿石 | 原价 | 新价 |
| --- | ---: | ---: |
| Ice | 133 | 122 |
| Tratinite | 100 | 149 |
| Bastal | 300 | 383 |
| Dexalate | 300 | 306 |
| Salican | 600 | 476 |
| Corund | 700 | 719 |
| Blumanite | 2750 | 2179 |
| Rokannite | 7200 | 2979 |
| Hephite | 4250 | 6329 |
| Vulspar | 8000 | 6471 |
| Galumite | 24000 | 12405 |
| Hebalinazumtharain | 41500 | 15858 |

### 制造产品（模块、炮塔、燃料、可部署物）

```text
材料成本 M_T = Σ(配方数量 q_i,T × 矿石新价 P_ore,i)
单位建造点数工时费 w_bp = 标准建造工时费率 W_craft0 ÷ 标准建造速度 V_ref = 5 信用点/buildPoint
建造工时费 C_labor,T = w_bp × 建造点数 BP_T
核心成本 core_T = M_T + C_labor,T
单件占用 v = 格宽 GridWidth × 格高 GridHeight ÷ 最大堆叠 MaxStackSize
空间修正 r_space = clamp(空间修正系数 s_S × (v − 1), r_space_min, r_space_max)
```

```text
标准建造速度 V_ref = 10 buildPoints/秒
标准建造工时费率 W_craft0 = 50 信用点/标准建造秒
单位建造点数工时费 w_bp = W_craft0 ÷ V_ref = 5 信用点/buildPoint
建造点数 BP_T = 对应科技等级 T 的建造点数（T1 取 BuildPointCost，T2～T6 取 BuildCostOverrides）
配方数量 q_i,T = 对应科技等级 T 的配方中第 i 种矿石的消耗数量
矿石新价 P_ore,i = 按矿石公式计算的该矿石新价
空间修正系数 s_S = 5%
空间修正下限 r_space_min = -20%
空间修正上限 r_space_max = +100%
最大堆叠 MaxStackSize = ItemData 行的最大堆叠；燃料按调整后的 10 计算
```

#### 级别修正

```text
受限模块 / 舰船：r_level = s_L × (L − 1)
通用模块：r_level = r_uni
炮塔：r_level = s_L × (L_turret − 1)
```

```text
级别修正步长 s_L = 10%
战斗机级别 L_Fighter = 1
护卫艇级别 L_Corvette = 2
护卫舰级别 L_Frigate = 3
巡洋舰级别 L_Cruiser = 4
主力舰级别 L_Capital = 5
受限模块级别 L = 该模块 moduleSizes 对应的最高舰级级别（L_Fighter～L_Capital）
通用模块级别修正 r_uni = 5%
小型炮塔级别 L_Small = 1.5
中型炮塔级别 L_Medium = 2.5
大型炮塔级别 L_Large = 3.5
巨型炮塔级别 L_Huge = 4.5
```

#### 科技修正

```text
r_tech,T = 对应科技等级的科技修正
```

```text
T1 科技修正 r_tech,1 = 15%
T2 科技修正 r_tech,2 = 30%
T3 科技修正 r_tech,3 = 50%
T4 科技修正 r_tech,4 = 110%
T5 科技修正 r_tech,5 = 170%
T6 科技修正 r_tech,6 = 200%
```

#### 按类别应用

```text
模块 / 炮塔 T 级价格 P_T = round(core_T × (1 + r_space) × (1 + r_level) × (1 + r_tech,T))
BaseValue = P_1
TechLevelPrices[T] = P_T（T = 1..6）

燃料 / 可部署物价格 P = round(core_1 × (1 + r_space))
（燃料与可部署物无科技等级，不乘级别、科技修正）
```

模块、炮塔、燃料、可部署物本体价格不乘阵营倍率。三种燃料的 `MaxStackSize` 统一改为 10（Small 20→10、Medium 10 不变、Large 5→10），空间修正中的 `MaxStackSize` 按调整后的 10 计算；第一版不额外加压缩率修正。

| 燃料 | 堆叠 | 整组每格燃料 | 原价 | 新价 |
| --- | ---: | ---: | ---: | ---: |
| Small | 10 | 20,000 | 500 | 1370 |
| Medium | 10 | 25,000 | 2500 | 4411 |
| Large | 10 | 55,556 | 12500 | 14788 |

### 舰船

```text
材料成本 M_ship = Σ(建造配方数量 q_i × 矿石新价 P_ore,i)
建造工时费 C_labor,ship = w_bp × 舰船建造点数 BP_ship
核心成本 core_ship = M_ship + C_labor,ship
级别修正 r_level,ship = s_L × (L_ship − 1)
舰船价格 P_ship = round(core_ship × (1 + r_level,ship) × m_faction)
```

```text
舰船配方数量 q_i = ShipData.BuildCost 中第 i 种矿石的消耗数量
舰船建造点数 BP_ship = ShipData.BuildPointCost
舰船级别 L_ship = 按 ShipData.SizeClass 取对应舰级级别（L_Fighter～L_Capital）
阵营倍率 m_faction = 真特色取 m_true，广义特色取 m_broad，其余取 m_generic
```

舰船不计算空间/机库修正，也没有独立科技等级倍率；结果写入 `ShipData.Price`。零价舰船不修改。

### 阵营与蓝图

```text
物品目标价 P_item,target = round(P_item,1 × m_target)
舰船目标价 P_ship,target = P_ship（舰船价已含阵营倍率）
蓝图价格 P_blueprint = round(b_bp × P_target)
```

```text
通用倍率 m_generic = 100%
广义特色倍率 m_broad = 110%
真特色倍率 m_true = 120%
受限武器目标倍率 m_restricted = 110%（Railgun 3 件、PulseCannon 3 件）
普通物品目标倍率 m_item = 100%
通用蓝图倍数 b_generic = 10
广义特色蓝图倍数 b_broad = 11
真特色蓝图倍数 b_true = 12
```

- 真特色：单一阵营交易表独占的 8 艘 Saidar / Sulaki 舰船，以及对应的 8 张舰船蓝图。舰船价格乘 `m_true`，蓝图乘 `b_true`，等效于目标基础价的 `12 × 120% = 14.4×`。
- 广义特色：4 艘 Inari 舰船及 4 张蓝图，以及受限武器 Railgun 3 件、PulseCannon 3 件及对应 6 张蓝图。舰船价格乘 `m_broad`，蓝图乘 `b_broad`，等效于目标基础价的 `11 × 110% = 12.1×`。
- 其余通用物品与舰船：`m_generic`，蓝图乘 `b_generic`，等效于目标基础价的 `10×`。
- 测试蓝图 `Blueprint_Ship_Fighter_Crab` 保持原值。

### 不修改的内容

- 非制造、非蓝图物品（`Item_Credits`、`Item_Commodities`、`Item_Food_Supplies`、`Item_Precious_Ingots`、`Item_DogTag`、`Item_DataLog_Bounty`、`Item_DataLog_BatoomasJournal`、`Item_Captain_Test`、`Item_Small_Testing_Afterburner`）
- 6 个 Spinal 炮塔
- 测试蓝图 `Blueprint_Ship_Fighter_Crab`
- 零价舰船
- 站点市场存档缓存 `StationItemPrice.BasePriceCredits`

## 校验结果

- 合并容器：38 个包（32 张原 ItemNamesZH 表 + 6 张 DescrZH 舰船/EscapePod 表）+ 1 个 ContainerHeader，共 39 个 chunk；容器编号唯一
- `retoc verify` / `retoc info` / `retoc list` / `retoc unpack-raw`：通过，目录索引 38 个包路径完整
- Masada Mod Manager 自带 `PackInspector.Read` 校验合并后的 ZIP 资源：通过，`ContainerId=9f5088c970f538a7`，39 个资源，无警告
- CUE4Parse 回读（显式容器 + 默认优先级解析两种方式）：767 项检查，0 处不匹配
- 所有模块（348 点）、炮塔（228 点）、舰船（31 艘）、燃料（3）、可部署物（2）、蓝图（131）新价均 ≥ 原价
- 中文本地化抽查保留：燃料、蓝图、舰船描述仍为中文
- 燃料堆叠 Small/Large 已回读为 10

详细数值见 `reports/price_table.csv`；构建过程见 `build_mod.py`、`package.py`，校验记录见 `reports/validation_csharp.txt`。

## 开发

- `build_mod.py`：计算全部新价格，原地补丁 DataTable 并打包合并后的 IoStore 容器。
- `package.py`：将容器打包为可导入 Mod 管理器的资源包 ZIP。
- `reports/`：1.0.0 的价格表、预期值、构建摘要与离线校验快照。
- 生成脚本依赖本地 `_tools/MasadaTools`（retoc、repak 及解包数据），该目录和 `build/`、`dist/`、`work_*`、`test_paks/` 均不纳入版本控制。

## 注意

- 站点市场存档里的 `StationItemPrice.BasePriceCredits` 是运行期缓存；旧存档已有站点可能仍显示旧基准价，新市场/新存档或市场刷新后会使用新价格。
- 联机时服务端与其他玩家应使用相同数据包；使用前建议备份 `%LOCALAPPDATA%\Masada\Saved\SaveGames`。
- 本 Mod 按 Build 27304004 的容器/数据偏移制作；游戏更新后需重新生成。
