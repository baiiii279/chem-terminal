# Issue tracker: GitHub

活动记录写在 GitHub Issues，仓库 `baiiii279/chem-terminal`。所有操作用 `gh`，在仓库目录内执行时 `gh` 自动识别。

## 常用操作

- 建一条：`gh issue create --title "..." --body "..."`。
- 读一条：`gh issue view <number> --json number,title,body,labels,comments`。
- 列未关闭：`gh issue list --state open --json number,title,labels`。
- 评论：`gh issue comment <number> --body "..."`。
- 加减标签：`gh issue edit <number> --add-label "..."` / `--remove-label "..."`。
- 关闭：先评论说明，再 `gh issue close <number>`。

## 父子与阻塞

- 挂子 issue：`gh issue create --parent <parent> ...`，或 `gh issue edit <parent> --add-sub-issue <child>`。
- 加阻塞：`gh issue edit <child> --add-blocked-by <blocker>`。
- 数未关的阻塞项：`gh api repos/baiiii279/chem-terminal/issues/<n> --jq .issue_dependencies_summary.blocked_by`，返回 0 可开工。
- 旧版 `gh` 不支持时，在子 issue 正文首行写 `Part of #<parent>` 与 `Blocked by: #<n>`。

## PR 算不算请求

**不算。** triage 只处理 issue。

## 技能那两句固定说法

「发布到 issue tracker」是建 issue；「取出相关工单」是读一条 issue。

## 探索式工作

一条带 `wayfinder:map` 的 issue 当地图，正文分已知事实、已定决策、未解的雾三块。子 issue 当路标，标签 `wayfinder:research`、`wayfinder:prototype`、`wayfinder:grilling`、`wayfinder:task`。挑下一个可做的：列未关闭子 issue，去掉有未关阻塞项的和已指派的，按顺序取第一个。认领用 `gh issue edit <n> --add-assignee @me`。
