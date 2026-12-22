# Spica-SDL

为 SpicaUI 构建精简版静态 SDL3 的 CI 仓库。固定使用 SDL **3.4.20**，在 GitHub Actions 里构建，并把各平台静态库产物发布到 GitHub Release。SpicaUI 用 NativeAOT 发布，SDL3 会静态链接进最终可执行文件，不再附带动态库。

## 构建配置

按 SpicaUI 实际用到的能力裁剪：

- 保留：Video、Render、Events、输入法、光标、剪贴板、显示器信息
- macOS 只保留 Metal 渲染
- Windows 只保留 Direct3D 11 渲染（保留软件渲染回退）
- Linux 支持 X11 / Wayland 和 OpenGL / OpenGL ES（保留软件渲染和 offscreen 驱动，方便以后做无显示环境测试）
- 关闭：Audio、GPU、Camera、Joystick、Haptic、HIDAPI、Power、Sensor、Dialog、Tray、OpenGL/OpenGL ES、Vulkan

## 产物

每次发布会在 Release 中上传：

- `SDL3-osx-arm64.a`
- `SDL3-osx-x64.a`
- `SDL3-linux-x64.a`
- `SDL3-linux-arm64.a`
- `SDL3-win-x64.lib`
- `SHA256SUMS.txt`

对应放进 SpicaUI 的位置：

```text
native/osx-arm64/SDL3.a
native/osx-x64/SDL3.a
native/linux-x64/SDL3.a
native/linux-arm64/SDL3.a
native/win-x64/SDL3.lib
```

## 触发方式

- 在 Actions 页面手动运行 `Build minimal SDL3`，输入 release tag（默认 `sdl-3.4.20-static`）
- 推送 `sdl-*` tag 时自动构建并发布

## 校验

构建时会检查：

- SDL 源码压缩包的 SHA-256
- macOS 产物的架构与目标一致（单架构薄库），Linux 产物 ELF 架构与目标一致
- `symbols/required-symbols.txt` 里的 SDL 符号在静态库中全部有定义
