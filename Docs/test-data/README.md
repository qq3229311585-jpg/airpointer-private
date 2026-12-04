# 测试数据 / Test data (2026-12-03 ~ 12-04)

普通款 AirPods（产品 ID 0x2030）充电盒的原始运动数据，开发滚动、敲背面、方向修正和桌面模式时录的。
Raw motion data from a standard AirPods case, recorded while developing scrolling, back taps, pointing correction and desk mode.

- `recordings/`：用“动作录制”窗口导出的带标签片段（文件夹名 = 时间_动作名称；`info.json` 里有说明）。
  空中：鼠标移动、鼠标滚动；桌面：鼠标移动（桌面版）。
- `sessions/`：App 每次连接自动记下的整段会话（`motion-rows.csv` + `native.log`），包括实际使用时的数据。
- `closed-case-grip.json`、`closed-case-sensor-calibration.json`：录制时的握持校准和传感器零点。

`motion-rows.csv` 列：`seq,service,sensor_us,host_uptime,x,y,z`。service 11 = 加速度（g），12 = 陀螺（°/s），
普通款已重映射成 Pro 的编号；x/y/z 单位 1e-5。回放方法见 `Docs/scroll-alternatives/` 和 `Docs/desk-mode/`。

已去掉设备蓝牙地址（`closed-case-target.txt` 未上传）。License: GPL-3.0-or-later，同仓库。
