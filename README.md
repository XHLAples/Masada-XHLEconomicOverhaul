# Masada 物价重制 Mod（Build 27304004）

## 安装

只导入一个资源 Mod：

- `dist/MasadaPrice.zip`：单容器合并版，内含全部改动（矿石、模块、炮塔、燃料、可部署物、蓝图 + 舰船 `ShipData.Price`）

优先级设为 `99`，高于现有中文资源包（DescrZH 80、ItemNamesZH 90）。容器编号独立（管理器显示为 `9f5088c970f538a7`），不再与 DescrZH / ItemNamesZH 或其它 Mod 冲突。之前拆分的 `MasadaPriceCore.zip`、`MasadaPriceShips.zip`、`MasadaPriceBundle.zip` 已作废并被替换。

## 计算规则

**整体思路**：价格先由矿石/配方和工时费算出核心成本，再按物品类别依次套用空间、级别、科技和阵营修正，最终四舍五入为整数。所有产物只在最终一步取整，避免中间环节反复舍入造成偏差。以下公式中的 `round(...)` 表示四舍五入到整数（ROUND_HALF_UP），结果写入游戏内的 float32 字段；`clamp(x, 下限, 上限)` 表示把数值限制在闭区间内；`min(a, b)` 取较小值。

数据来源：`ItemData`（配方、建造点数、格宽、格高、堆叠、重量、科技等级、分类、链接表）、`ShipData`（舰船建造配方、建造点数、价格、舰级）、`TradeData`（阵营独占关系）、`DT_Asteroids` / `DT_AsteroidBelt`（开采难度、刷新权重）、`ModuleData` / `TurretData`（模块尺寸、炮塔尺寸）。

### 矿石

**思路**：矿石只保留开采劳动成本、运输修正和刷新稀缺修正三项，不叠加产品级别、科技或阵营修正。保底价格保证任何矿石都有基础价值；采矿工时费按矿石开采难度相对标准效率换算；运输修正按单件占用空间与重量的加权复杂度相对基准值浮动并限幅；刷新稀缺修正按三混合矿带刷新权重均值的反比开方并封顶。

```text
采矿工时费 = 采矿工时费率 × 开采难度 ÷ 标准效率
标准效率 = 基准开采难度 × 标准采掘效率
单件占用 = 格宽 × 格高 ÷ 最大堆叠
运输复杂度 = 空间权重 × (单件占用 ÷ 基准占用) + 重量权重 × (单件重量 ÷ 基准重量)
运输修正 = clamp(运输修正系数 × (运输复杂度 − 1), 运输修正下限, 运输修正上限)
区域刷新权重均值 = (Aramat 刷新权重 + Exodus 刷新权重 + Harra 刷新权重) ÷ (刷新权重基准 × 刷新区域数)
刷新稀缺系数 = min(稀缺上限, sqrt(1 ÷ 区域刷新权重均值))
刷新稀缺修正 = 稀缺修正系数 × (刷新稀缺系数 − 1)
矿石价格 = round((保底价格 + 采矿工时费) × (1 + 运输修正) × (1 + 刷新稀缺修正))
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
Aramat 刷新权重 w_Aramat = Aramat 矿带中该矿石的相对刷新权重
Exodus 刷新权重 w_Exodus = Exodus 矿带中该矿石的相对刷新权重
Harra 刷新权重 w_Harra = Harra 矿带中该矿石的相对刷新权重
无权重矿石均值 A_ice = 1（没有刷新权重的矿石直接按 1 计）
稀缺修正系数 s_R = 100%
稀缺上限 R_cap = 10
格宽 GridWidth = ItemData 行的格宽
格高 GridHeight = ItemData 行的格高
最大堆叠 MaxStackSize = ItemData 行的最大堆叠
单件重量 Weight = ItemData 行的重量
```

新矿石价格：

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

**思路**：先按当前科技等级的配方消耗量乘对应矿石新价得到材料成本，再按建造点数换算工时费，两者相加得到核心成本。核心成本之后乘空间修正；模块和炮塔再乘级别、科技和阵营修正，燃料和可部署物只保留空间修正。同一物品的 T1～T6 配方和建造点数分别计算，最终得到各科技等级价格。

```text
材料成本 = Σ(配方数量 × 矿石新价)
单位建造点数工时费 = 标准建造工时费率 ÷ 标准建造速度
建造工时费 = 单位建造点数工时费 × 建造点数
核心成本 = 材料成本 + 建造工时费
单件占用 = 格宽 × 格高 ÷ 最大堆叠
空间修正 = clamp(空间修正系数 × (单件占用 − 1), 空间修正下限, 空间修正上限)
```

```text
标准建造速度 V_ref = 10 buildPoints/秒
标准建造工时费率 W_craft0 = 50 信用点/标准建造秒
单位建造点数工时费 w_bp = W_craft0 ÷ V_ref = 5 信用点/buildPoint
建造点数 BP_T = 对应科技等级的建造点数（T1 取 BuildPointCost，T2～T6 取 BuildCostOverrides）
配方数量 q_i,T = 对应科技等级的配方中第 i 种矿石消耗数量
矿石新价 P_ore,i = 按矿石公式计算的该矿石新价
空间修正系数 s_S = 5%
空间修正下限 r_space_min = -20%
空间修正上限 r_space_max = +100%
格宽 GridWidth = ItemData 行的格宽
格高 GridHeight = ItemData 行的格高
最大堆叠 MaxStackSize = ItemData 行的最大堆叠；燃料按调整后的 10 计算
```

#### 级别修正

**思路**：舰船和受限模块按舰级从战斗机到主力舰每级递增 10%；受限模块取自身允许尺寸中的最高舰级；没有固定尺寸限制的通用模块价格按槽位与舰级出现频率加权平均计算级别修正，本版取整为固定 +5%；炮塔没有舰级，按尺寸区间取中点（小型 1.5 级、中型 2.5 级、大型 3.5 级、巨型 4.5 级）换算。

```text
受限模块 / 舰船级别修正 = 级别修正步长 × (级别 − 1)
通用模块级别修正 = 通用模块级别修正值
炮塔级别修正 = 级别修正步长 × (炮塔级别 − 1)
```

```text
级别修正步长 s_L = 10%
战斗机级别 L_Fighter = 1
护卫艇级别 L_Corvette = 2
护卫舰级别 L_Frigate = 3
巡洋舰级别 L_Cruiser = 4
主力舰级别 L_Capital = 5
受限模块级别 L = 该模块 moduleSizes 对应的最高舰级级别（L_Fighter～L_Capital）
通用模块级别修正值 r_uni = 5%
小型炮塔级别 L_Small = 1.5
中型炮塔级别 L_Medium = 2.5
大型炮塔级别 L_Large = 3.5
巨型炮塔级别 L_Huge = 4.5
```

#### 科技修正

**思路**：科技/级别只在最终乘区生效，避免和矿石或配方成本重复叠加。科技修正从 T1 的 +15% 起步，保证低级产品仍有合理利润，随后逐级提高到 T6 的 +200%；燃料与可部署物没有科技等级。

```text
对应科技等级的科技修正 = 该科技等级的科技修正值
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

**思路**：模块和炮塔每个科技等级分别计算核心成本并乘空间、级别、科技、阵营四项修正，T1 价格写入物品基础价，其余五级写入科技等级价格表。燃料和可部署物只有单级价格，不乘级别和科技修正；三种燃料的最大堆叠统一改为 10，使单格携带量可直接比较，第一版不额外加压缩率修正，空间修正按调整后的堆叠 10 计算。

```text
模块 / 炮塔各科技等级价格 = round(核心成本 × (1 + 空间修正) × (1 + 级别修正) × (1 + 科技修正) × 阵营倍率)
物品基础价格 = 模块 / 炮塔 T1 价格
科技等级价格 = 各科技等级算出的价格（T1～T6）
燃料 / 可部署物价格 = round(核心成本 × (1 + 空间修正) × 阵营倍率)
```

```text
通用阵营倍率 m_generic = 100%
广义特色阵营倍率 m_broad = 110%
真特色阵营倍率 m_true = 120%
小型燃料最大堆叠 Stack_Small = 10
中型燃料最大堆叠 Stack_Medium = 10
大型燃料最大堆叠 Stack_Large = 10
```

| 燃料 | 堆叠 | 整组每格燃料 | 原价 | 新价 |
| --- | ---: | ---: | ---: | ---: |
| Small | 10 | 20,000 | 500 | 1370 |
| Medium | 10 | 25,000 | 2500 | 4411 |
| Large | 10 | 55,556 | 12500 | 14788 |

### 舰船

**思路**：舰船同样以建造成本（矿石材料新价加建造工时费）为核心，再乘舰级修正和阵营倍率；取消独立机库/空间修正，也不单独乘科技倍率。只有正价且带建造配方的舰船参与计算，零价舰船保持原值。

```text
材料成本 = Σ(舰船配方数量 × 矿石新价)
建造工时费 = 单位建造点数工时费 × 舰船建造点数
核心成本 = 材料成本 + 建造工时费
舰船级别修正 = 级别修正步长 × (舰船级别 − 1)
舰船价格 = round(核心成本 × (1 + 舰船级别修正) × 阵营倍率)
```

```text
舰船配方数量 q_i = ShipData.BuildCost 中第 i 种矿石的消耗数量
舰船建造点数 BP_ship = ShipData.BuildPointCost
舰船级别 L_ship = 按 ShipData.SizeClass 取对应舰级级别（L_Fighter～L_Capital）
阵营倍率 m_faction = 真特色舰船取真特色阵营倍率，广义特色舰船取广义特色阵营倍率，其余取通用阵营倍率
```

### 阵营与蓝图

**思路**：阵营倍率只在目标本体价格中体现一次：通用 100%，广义特色 110%（4 艘 Inari 舰船和 Railgun/PulseCannon 共 6 件受限武器），真特色 120%（Saidar / Sulaki 单一阵营独占的 8 艘舰船）。蓝图价格等于目标最终价乘蓝图倍数：通用蓝图 10 倍，广义特色蓝图 11 倍，真特色蓝图 12 倍；因此等效为通用目标基础价的 10 倍、广义目标的 `11 × 110% = 12.1` 倍、真特色目标的 `12 × 120% = 14.4` 倍。测试蓝图 `Blueprint_Ship_Fighter_Crab` 保持原值。

```text
物品目标价 = 目标物品 T1 价格
舰船目标价 = 目标舰船价格
蓝图价格 = round(蓝图倍数 × 目标价)
```

```text
通用物品 / 舰船阵营倍率 m_generic = 100%
广义特色物品 / 舰船阵营倍率 m_broad = 110%
真特色物品 / 舰船阵营倍率 m_true = 120%
通用蓝图倍数 b_generic = 10
广义特色蓝图倍数 b_broad = 11
真特色蓝图倍数 b_true = 12
```

- 真特色：单一阵营交易表独占的 8 艘 Saidar / Sulaki 舰船，以及对应的 8 张舰船蓝图。舰船本体乘 120%，蓝图再乘 12，等效目标基础价的 `14.4×`。
- 广义特色：4 艘 Inari 舰船及 4 张蓝图，以及受限武器 Railgun 3 件、PulseCannon 3 件及对应 6 张蓝图。物品/舰船本体乘 110%，蓝图再乘 11，等效目标基础价的 `12.1×`。
- 其余通用物品与舰船：本体倍率 100%，蓝图乘 10，等效目标基础价的 `10×`。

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
