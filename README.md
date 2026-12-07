# 娜塔莎 Q 版鼠标指针 · Natasha Cursor

> 把 Windows 的系统箭头换成**粉色爱心箭头**，让 Q 版娜塔莎蹲在指针右下角陪你。
> 她会撅屁股、会为双击欢呼、会把你删掉的文件**一拳打飞出屏幕**、会走到编辑栏后面趴着看你打字，
> 你一走神她还会自己坐下、玩球、吃零食、数星星 —— 一个真的「活」着的小伙伴。

![效果预览](site/preview.png)

**当前版本：v1.9 菜单跟随文件版** · 仅支持 Windows 10 / 11 64 位 · 免安装 EXE 可直接运行

---

## 效果一览

| 你的操作 | 娜塔莎的反应 |
| --- | --- |
| 单击网页 / 空白处 | 粉色「么么哒~」+ 爱心 + 弹跳 |
| 双击（0.36 秒内两次） | 欢呼跳跃 +「哇! 双击耶~」+ 彩色纸屑 |
| 单击文件 / 程序图标 | 撅屁股回头 +「搞定啦~」+ 尘土飞扬 |
| 鼠标侧键 1 / 2 | 「冲鸭!!」星星 /「好耶~」彩色星星 |
| **右键任意位置** | 菜单贴在所点**文件右侧约 14px**，右边到屏幕边缘自动翻到左侧、下方放不下翻上方；她小跑到旁边做一次性弹性指向，不抖、不画气泡、不连线、不挡任何选项 |
| **任意方式删除文件** | 出拳 +「删掉啦! 打飞~」，图标旋转加速冲出屏幕，带速度线 / 碎片 / 金星（Delete、右键删除、拖进回收站都能触发） |
| **正在打字** | 缓动到编辑栏后面趴下围观，每打一字后退一步并留脚印；台词在玩偶下方，不遮挡输入、不压输入法候选栏 |
| 思考但没打字 | 仍保持趴着围观 +「思考中…」，不会跳回默认待机 |
| 静止 2.5 秒 | 9 种待机小动作，每 3.2 秒换一个，0.62 秒交叉淡入柔和过渡：坐下 / 玩球 / 吃零食 / 伸懒腰 / 数星星 / 喝饮料 / 打拳 / 摇一摇 / 探头 |

![指向姿势](assets/pose_point.png)

---

## 快速开始（不想配环境）

1. 到本仓库的 **Releases** 页面下载 `NatashaCursor.exe`（免安装，约 35 MB），双击即可。
2. 系统箭头变成粉色爱心箭头，娜塔莎蹲在右下角陪你。试试双击、右键、删个文件、打字，或者放着不动两三秒。
3. 退出：按 **`Ctrl + Shift + Q`**（推荐，会自动恢复 Windows 原版箭头）；或双击 `RestoreCursor.exe`（程序异常崩溃时也能强制恢复）。

> 首次运行若被 SmartScreen 拦截，点「更多信息」→「仍要运行」。
> 全屏游戏里玩偶装饰可能不显示，但粉色箭头依然有效。

`menu_pos.txt` 默认内容为 `auto`，即右键菜单智能跟随所点文件，**无需任何配置**。
只有把它改成 `x,y`（例如 `300,200`）才会强制固定到该屏幕坐标，这是旧版本的兼容行为。

---

## 从源码运行 / 自行打包

```bash
# 依赖
pip install -r requirements.txt

# 直接运行（会接管系统箭头，按 Ctrl+Shift+Q 退出并恢复）
python natasha_cursor.py

# 打包成免安装 EXE
pip install pyinstaller
python -m PyInstaller --noconfirm "娜塔莎鼠标指针.spec"
```

产物在 `dist/`。`恢复光标.spec` 用于单独打包恢复工具。
`assets/` 里已经包含全部 9 张姿势图与 `.cur` 光标文件，打包时会被内嵌进 EXE，运行时不需要额外文件。

---

## 目录结构

```
natasha_cursor.py        主程序：状态机、低级钩子、场景检测、渲染、菜单定位
assets/                  Q 版形象、9 张姿势图、光标文件（见 LICENSE 中的素材声明）
  poses/ poses2/          AI 生成的原始姿势图与抠图中间产物
make_cursor.py           .cur 光标生成
extract_*.py             抠图 / 姿势提取脚本
restore_cursor.py        强制恢复 Windows 原版箭头的独立小工具
e2e_test.py              端到端测试（右键落位、删除打飞、打字围观等）
*.spec                   PyInstaller 打包配置
release/                 源码分发包（含使用说明）
site/index.html          GitHub 风格下载页，可用 GitHub Pages 免费托管
site/preview.png         预览图
push_to_github.bat       一键推送脚本（首次上传用）
```

`build/`、`dist/`、`release_exe/`、`_e2e/`、`*.exe`、`*.pkg` 都由 `.gitignore` 排除：它们是可再生的构建产物或含真实桌面截图的测试产物，不进版本库。

---

## 实现要点

纯 Python + Win32 API，没有第三方 GUI 框架：

- **分层透明窗口**：`WS_EX_LAYERED | TRANSPARENT | TOOLWINDOW | NOACTIVATE | TOPMOST`，用 `UpdateLayeredWindow` + GDI DIBSection + `BLENDFUNCTION` 逐帧合成 RGBA，鼠标完全穿透。
- **输入捕获**：`WH_MOUSE_LL` / `WH_KEYBOARD_LL` 低级钩子区分左键、双击、右键、两个侧键；钩子内只置标志、不持锁，避免卡死。
- **光标替换**：`SetSystemCursor` + `LoadCursorFromFileW` 换成粉色爱心箭头；`Ctrl+Shift+Q` 热键负责还原。
- **右键菜单定位**：枚举 `#32768` 菜单窗口，`_menu_target()` 计算贴文件右侧 / 贴边翻转的落位，整段右键会话只 `SetWindowPos` 一次 —— 这是「零抖动」的关键；玩偶窗口用 `HWND_TOPMOST` 压在菜单之上但与菜单横向零重叠。
- **删除检测**：`SHChangeNotifyRegister` + `SHQueryRecycleBinW` 异步低频轮询，配合 Delete 键标志，覆盖各种删除方式。
- **打字围观**：`GetGUIThreadInfo` 取插入符位置，`ClientToScreen` 换算，逐字后退。
- **待机过渡**：`GetLastInputInfo` 判空闲，姿势切换用 smoothstep 做玩偶 / 粒子 / 台词三层交叉淡入，不硬跳帧。

---

## 在线下载页

`site/index.html` 是一个独立的静态下载页（当前也托管在 WorkBuddy 分享链接）。
建好本仓库后，可以在 **Settings → Pages → Deploy from a branch → main / root** 免费启用 GitHub Pages，
再把页面里的下载按钮指向 Release 附件地址，就能得到 `https://<你的用户名>.github.io/natasha-cursor/` 这样的永久下载页。

Release 附件建议放这两个文件（单文件上限 2 GB，不计入仓库体积）：
`NatashaCursor.exe`、`RestoreCursor.exe`。

---

## 素材与授权

**代码开源，素材保留** —— 详见 [LICENSE](LICENSE)。

- 全部源码（`.py` / `.spec` / `.bat` / `site/index.html`）采用 **MIT License**，可自由使用、修改、分发。
- `assets/` 与 `release/assets/` 下的所有 PNG / `.cur` 图片是 **AI 生成的角色形象**，**不在 MIT 授权范围内**，仅允许随本项目作个人、非商业的学习与使用；请勿单独拆出再分发、售卖或用作素材包。
- 角色名称及可能涉及的第三方 IP 权益归各自权利人所有。本项目是个人兴趣作品，与任何官方作品无关联。

---

## 已知限制

- 仅 Windows 10 / 11 64 位；部分全屏独占应用下装饰层不可见（光标本身仍生效）。
- 修改 `menu_pos.txt` 后需重启程序才生效。
- 若程序被强制结束导致箭头没还原，双击 `RestoreCursor.exe` 即可。
