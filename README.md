# Masada 物价重制 Mod（Build 27304004）

## 安装

只导入一个资源 Mod：

- `dist/MasadaPrice.zip`：单容器合并版，内含全部改动（矿石、模块、炮塔、燃料、可部署物、蓝图 + 舰船 `ShipData.Price`）

优先级设为 `99`，高于现有中文资源包（DescrZH 80、ItemNamesZH 90）。容器编号独立（管理器显示为 `9f5088c970f538a7`），不再与 DescrZH / ItemNamesZH 或其它 Mod 冲突。之前拆分的 `MasadaPriceCore.zip`、`MasadaPriceShips.zip`、`MasadaPriceBundle.zip` 已作废并被替换。

## 本版规则

### 矿石

```text
P0 = 50
W_mine = 500 信用点 / 标准采掘器·秒
C_mine = D / 150 × 500 = (10/3) × D
s_R = 100%，R_cap = 10
运输：θ=0.5/0.5，v_ref=0.04，w_ref=25，s_T=10%，clamp[-20%, +50%]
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

### 产品

```text
V_ref = 10 buildPoints/秒
W_craft0 = 50 信用点/标准建造秒 → 工时费 = 5 × buildPoints
挖矿 : 生产 = 500 : 50 = 10 : 1

空间修正：v = 格数/堆叠，r_space = 5% × (v−1)，clamp[-20%, +100%]
级别修正：步长 10%（舰船 Fighter 0% / Corvette 10% / Frigate 20% / Cruiser 30% / Capital 40%）
炮塔：Small 5% / Medium 15% / Large 25% / Huge 35%
受限模块：按 ModuleSizes 对应舰级
通用模块：固定 +5%（按槽位×舰级出现频率加权约为 4.55%/4.53%）
舰船：取消机库空间修正
科技修正：T1 +15% / T2 +30% / T3 +50% / T4 +110% / T5 +170% / T6 +200%
（燃料、可部署物不吃科技表）
```

### 燃料

三种燃料 `MaxStackSize` 统一改为 10（Small 20→10，Large 5→10，Medium 不变）；沿用通用公式，**不额外加压缩率修正**。

| 燃料 | 堆叠 | 整组每格燃料 | 原价 | 新价 |
| --- | ---: | ---: | ---: | ---: |
| Small | 10 | 20,000 | 500 | 1370 |
| Medium | 10 | 25,000 | 2500 | 4411 |
| Large | 10 | 55,556 | 12500 | 14788 |

### 阵营与蓝图

```text
通用物品 100%；广义特色 110%；真特色 120%
通用蓝图 = 10 × 物品最终价
广义特色蓝图 = 11 × 物品最终价（基础价 × 12.1）
真特色蓝图 = 12 × 物品最终价（基础价 × 14.4）
```

- 真特色：Saidar / Sulaki 单一阵营独占的 8 艘船 + 8 张蓝图
- 广义特色：Inari 舰船 4 艘 + 4 张蓝图；受限武器 Railgun 3 件 + PulseCannon 3 件及对应 6 张蓝图
- 测试蓝图 `Blueprint_Ship_Fighter_Crab` 保持原值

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
