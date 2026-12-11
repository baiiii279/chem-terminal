# 架构

本文件是架构与数据契约的唯一事实源。代码与本文冲突时以本文为准，改契约先改本文。

## 三层

场景层 `domain/<scene>/` 是纯数据，人写五份 JSON：人、资产、动作、词表、规则，另加一份演示用例。这一层可以随便改，不需要动代码。

引擎层 `src/engine/` 不含领域名词。它只认三类对象：消耗品（有库存）、设备（有开关状态）、空间（有开放时段）。它不知道对象具体是什么，只知道属于哪一类。

运行层是系统写的：台账（内存中的库存余量）、审计链（每次判定的哈希记录）、待同步队列（后续接）。

## 七步判定

每一步只做一件事，任何一步缺必需信息就停在那一步。

1. 身份。卡号查人，查不到记 `subject.known=false`。
2. 理解。词表把话解析成动作与对象，解析不出返回回问，不进规则。
3. 对象。对象在资产表里查不到记 `object.known=false`。
4. 资格。按动作要求与对象分类查人是否具备，结果记 `authz.qual_ok`。
5. 现场证据。动作要求设备开启时，检查该设备是否在开启集合里，结果记 `device.state_ok`；目标是空间时检查时段，结果记 `space.open_ok`。
6. 台账。动作消耗库存时检查余量是否够，结果记 `stock.enough`。
7. 结论。规则表按 `priority` 升序逐条比较，首个命中的规则给出处置，一条都不命中由兜底规则拒绝。

## 场景状态

场景里会变、判定要读的东西，全部定义在 `domain/chem-lab/state.json`。分三组。

**执行器**：终端发「开/不开」指令控的那两个，门锁与试剂柜锁。指令只是允许或不允许，物件怎么动是场景的事。

**状态项**：十样，各有取值、初始值、谁能改。`changed_by` 这一列是关键——它写明这一样由谁改，决定了「状态来自现场不来自人的嘴」。例如 `fume_hood.on` 只能由人拨场景里的开关改，判定读的是这个值，不是有人说的「我已经开了」。

| 状态项 | 取值 | 初始值 | 谁能改 |
| --- | --- | --- | --- |
| `door.open` | closed / open | closed | 人 |
| `door.lock` | locked / unlocked | locked | 执行器 |
| `cabinet.open` | closed / open | closed | 人 |
| `cabinet.lock` | locked / unlocked | locked | 执行器 |
| `fume_hood.on` | off / on | off | 人 |
| `autoclave.state` | idle / running / fault | idle | 人 |
| `centrifuge.state` | idle / running | idle | 人 |
| `people.present` | card 列表 | 空 | 刷卡 |
| `time.now` | ISO 8601 | 运行时取 | 系统 |
| `stock.<id>` | 大于等于 0 | 见 assets.json | 扣减 |

**装饰项**：实验台、电子天平、洗眼器、紧急喷淋、灭火器、废液桶、窗户、护目镜、手套。只求看起来真实，不进判定。加新东西时先问：它会不会变、变了一样要不要拦人？不会就放这里。

## 事实键

规则只能引用下列键，引用不存在的键在求值时抛错。

| 键 | 类型 | 含义 |
| --- | --- | --- |
| `subject.known` | bool | 卡号是否登记 |
| `object.known` | bool | 对象是否在资产表 |
| `intent.action` | str 或 null | 解析出的动作 |
| `intent.target` | str 或 null | 解析出的对象 |
| `intent.target_kind` | str 或 null | consumable、device、space |
| `intent.kind_matches` | bool | 动作要求的目标类别与对象类别是否一致 |
| `action.read_only` | bool | 该动作是否只读 |
| `action.consumes_stock` | bool | 该动作是否扣库存 |
| `authz.qual_ok` | bool | 资格是否满足 |
| `device.state_ok` | bool | 需要的设备是否已开启 |
| `stock.enough` | bool | 余量是否够取一次 |
| `space.open_ok` | bool | 是否在开放时段 |

场景状态接入后会再加一组键，名字直接沿用 `state.json` 里的状态项名：`door.open`、`fume_hood.on`、`autoclave.state` 这些。**它们现在还没接进引擎**，规则里引用会当场抛错。这是有意的——宁可报错，不猜一个默认值蒙混过去。接的活在任务 30。

## 规则格式

```json
{
  "id": "R-05",
  "priority": 5,
  "when": { "fact": "authz.qual_ok", "op": "eq", "value": false },
  "verdict": "DENY",
  "reason": "缺少这项操作需要的资格"
}
```

`op` 支持 `eq`、`neq`、`gte`、`lte`、`in`。规则按 `priority` 数值升序求值，首个命中即停。必须存在一条兜底规则，否则抛错。

## 数据结构

`Person` 卡号、姓名、角色、资格集合。

`Intent` 动作、对象、对象类别、是否听懂、原话。

`Outcome` 处置、命中规则、理由、事实快照、是否产生物理动作。

`Clarify` 回问文本。理解失败时返回它，不写审计。

`Ledger` 库存余量，取用时扣减，不足时抛错。

`Chain` 哈希链，每条记录含序号、前一条指纹、本条指纹、载荷。

## 不变量

一，引擎里不出现领域名词，由 `tests/test_no_domain_words.py` 强制。

二，审计只记载荷摘要与事实哈希，不记原话。

三，只读动作不产生物理动作，`Outcome.opens` 为假。

四，库存不足直接拒绝，不做部分满足。

五，规则按优先级首命中，兜底规则必须存在。

六，每条判定写一条审计，处置为限权且扣库存时先扣减再落账。
