# CLAUDE.md

给 AI 的约束。架构与数据契约看 `docs/ARCH.md`，这里只写检查拦不住、需要判断的事。

## 仓库定位

化学实验室准入终端的独立实现。Python 单仓加 pytest，只依赖标准库。场景数据在 `domain/`，判定引擎在 `src/engine/`，两者严格分离。

## 铁律

1. 门禁三条全绿才算完成：

```
.venv/Scripts/python.exe -m ruff check src tests
.venv/Scripts/python.exe -m mypy src
.venv/Scripts/python.exe -m pytest -q
```

判据：ruff 与 mypy 退出码 0，pytest 输出里 failed 与 error 均为 0。

本机 `python` 与 `py` 不在 PATH，只用仓内 `.venv`。PowerShell 用 `-X utf8`。

2. 引擎里不许出现领域名词。`src/engine/` 下任何 `.py` 文件不得出现试剂、通风橱、离心机、灭菌锅、实验室、盐酸、丙酮这类具体名词，也不得出现具体动作名。领域词汇只准待在 `domain/` 与 `tests/fixtures/`。这条由 `tests/test_no_domain_words.py` 强制。

3. 场景是数据，不是代码。新增一个试剂、一种设备、一条规则，只改 `domain/chem-lab/` 下的 JSON。改数据不用改引擎；需要改引擎才能加东西，说明抽象错了。

4. 判定顺序固定为七步：身份、理解、对象、资格、现场证据、台账、结论。任何一步缺必需信息就停在那一步并说明缺什么，不往下猜。

5. 审计只记哈希与摘要，不记原话。

## 领域规矩

单人场景。双人在场留到后续，代码里不预留“两个人”的分支，等真要做时再加。

库存不足直接拒绝，不做“允许少取”。

风险等级由资产表定死，模型给的标签只能抬高不能压低，取最大值。

## 文档纪律

改完代码在 `记录.md` 加一行：日期、改了什么、影响哪个模块。

判断一条规则该写哪里：能写成检查的写进代码或测试；检查拦不住的判断才写进本文件。不要因为纠正过一次就加一条永久规则。代码不写注释。

## Agent skills

工程类技能靠这几处配置找活、贴标签、读领域词。

### Issue tracker

活动记录在 GitHub Issues（`baiiii279/chem-terminal`），一律用 `gh` 命令行读写，PR 不算需求入口。见 `docs/agents/issue-tracker.md`。

### Triage labels

五个角色用同名标签：`needs-triage`、`needs-info`、`ready-for-agent`、`ready-for-human`、`wontfix`。见 `docs/agents/triage-labels.md`。

### Domain docs

单上下文：根目录 `GLOSSARY.md` 加 `docs/adr/`。见 `docs/agents/domain.md`。

## 协作方式

1. 每个结论带确定性标注：【已验证】跑过命令有输出，【未验证】只读了代码没跑，【推测】。
2. 改代码前给中文计划：改哪些文件、每步做什么、怎么验证。
3. 每完成一步给一条可复制粘贴的验收命令。
4. 主动报风险：哪里没测到、哪里有隐患。

## 边界

不写用户没有要求的功能。演示数据与判定结果均为模拟，材料里不得写成真实部署。
