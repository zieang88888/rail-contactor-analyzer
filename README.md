# 轨道车辆接触器动作特性分析与一致性评估软件

**Rail Contactor Analyzer · V1.0**　|　Windows 桌面应用　|　Python + Tk　|　中文界面

把线圈电流、通断指令和 A、B、C 三极触点状态放到同一条时间轴上，检查一次动作中的反跳，再比较同一台接触器多次吸合与释放的用时。数据、复核意见和导出结果都保存在本机。

![仿真动作解析，放大 KM-06 第 3 次吸合后 C 极的四次反跳](docs/images/contact-bounce.png)

> **运行范围**　内置数据来自仿真，默认限值只供演示。当前版本未连接实际试验台，不能用演示结论直接判定车辆设备合格或故障。

## 快速运行

在 Windows 上已用 Python 3.10.11、Tk 8.6 和 CustomTkinter 6.0.0 验证。请使用带 Tcl/Tk 的 Python，选择可写目录。窗口最小尺寸为 1100 × 720。

[下载源码 ZIP](https://github.com/zieang88888/rail-contactor-analyzer/archive/refs/heads/main.zip) 并解压，或通过 Git 克隆仓库。进入包含 `main.py` 的目录，打开 PowerShell 运行以下命令。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

首次安装依赖需要访问软件包源。安装完成后，双击 `启动软件.bat` 即可离线启动。程序会在本地创建 SQLite 数据库并载入[示例波形](data/示例波形.csv)，无需准备自己的试验文件。

## 两个可以复算的案例

保持“仿真”数据源和默认参数。按 **Ctrl+F**，输入表中的定位串并回车。

| 定位串 | 操作 | 可以验证的现象 |
| --- | --- | --- |
| `R02 KM-06 003` | 在“动作解析”选“吸合段”，双击表格中的“C 吸合” | 三极首次闭合仅相差 1 ms，但 C 极随后又断开了 4 次。 |
| `R01 KM-04 001` | 打开“一致性评估”，再看“高级图表”里的“动作序列” | 16 次吸合用时都低于 42 ms，组内仍提示“需复核”。 |

**一次动作里，弹跳跨度和累计断开时间有什么不同？** C 极首次闭合在 46.5 ms，最后一次闭合在 50.5 ms，首末相隔 4 ms。期间的四次断开各持续 0.5 ms，累计断开 2 ms。单击波形锁定游标，按左右方向键逐点核对，按 Esc 还原。

**16 次都没有超时，为什么整组还要复核？** KM-04 的吸合用时从 29.5 ms 到 39 ms，变异系数为 10.58%，超过演示设置中的 6%。单次用时与组内波动分别判断。

![KM-04 的 16 次吸合与释放延迟，右侧显示组内复核原因](docs/images/timing-consistency.png)

## 导入与导出

1. 用 **Ctrl+O** 打开 UTF-8 CSV。每行一个采样点，表头须为 `batch,unit,cycle,ms,cmd,amp,A,B,C`。参见[数据格式与计算方法](docs/data-format.md)。
2. 核对预览后确认导入。“仿真”和“导入”分开存储。导入前请检查同一批次及同一台设备的循环号是否重复。
3. 在“复核清单”记录意见。在“评估设置”修改参数后，软件会重算当前数据源并提示复核时参数与现值的不同。
4. 用 **Ctrl+E** 选择当前组或当前数据源全部循环，导出 HTML 评估报告、指标明细 CSV、原始波形 CSV 或变位明细 CSV。导出范围不跟随台账筛选。

本地数据库位于 `data/试验.db`，导出文件位于 `exports/`。两者可能含设备信息和复核意见。请妥善备份，提交问题时优先使用可复现的仿真输入。

## 测试与开发

```powershell
.\.venv\Scripts\python.exe -B -m unittest tests.test_engine -v
.\.venv\Scripts\python.exe -B tests/test_gui.py
```

第一条命令只依赖 Python 标准库。第二条需要桌面环境，会打开测试窗口，在内存数据库和临时目录里验证波形游标、导入、移除、重算及四类导出。

| 文件 | 职责 |
| --- | --- |
| `main.py`、`jiemian.py` | 应用入口、界面交互、参数设置与人工复核 |
| `dongzuo.py` | 触点变位、电流计算、单次判定与组内统计 |
| `cangku.py` | CSV 读取、SQLite 存储、HTML 和 CSV 导出 |
| `tuxing.py` | 波形浏览与统计图 |
| `jietu.py` | 可选的仿真界面截图工具，另需 Pillow |

截图工具只在指定 `--auto-screenshot` 时运行。它会截取屏幕上的应用窗口区域，存入 `screenshots/`。请确保没有其他窗口或通知遮挡，分享前检查截图内容。

## 许可证

本项目采用 [MIT 许可证](LICENSE)。第三方依赖保留各自的许可证。
