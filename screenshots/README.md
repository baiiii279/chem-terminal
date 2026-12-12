# 截图

每张都是浏览器实拍，不是效果图。对应代码在 `src/engine/` 与 `web/`，场景数据在 `domain/chem-lab/`。

| 文件 | 看什么 |
| --- | --- |
| `shot-01-initial.png` | 首版：天花板挡住视线，通风橱和试剂柜看不见。留着做对比。 |
| `shot-02-room.png` | 摘掉天花板后，四样物件第一次都能看见。 |
| `shot-03-layout.png` | 重排后的构图：门、通风橱、试剂柜、实验台各就各位。 |
| `shot-04-allow-hood-open.png` | 技术员A 说「开一下通风橱」，终端放行，通风橱打开。 |
| `shot-05-deny-qual.png` | 同一句话、同一个物件，换成学生B：拒绝，缺资格。 |
| `shot-06-final-allow.png` | 定稿画面：通风橱玻璃推拉门升起、内腔发亮、拨杆转绿，右侧是判定结论。 |
| `shot-07-cabinet-take.png` | 学生B 点柜里的盐酸瓶、说「我取点盐酸」，放行，柜门打开，柜内余量在 3D 里看得见。 |
| `shot-08-cabinet-debug.png` | 柜体半透明后能看见里面的瓶子，瓶数就是余量，取走一瓶就少一摞。 |
| `shot-09-short-stock-deny.png` | 取完再取：`DENY R-07 余量不足`，余量停在 0，不做部分满足。 |

要复现：`python run.py` 起服务，浏览器开 `http://127.0.0.1:8020/`，选角色、点物件、输一句话、按判定。

四条协议消息（`state`、`request`、`decision`、`command`）在右下角「协议消息」里能看到，接口是 `GET /api/log`。
