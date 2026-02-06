## 问题分析

### 1. WebSocket 连接不稳定

从截图可以看到 `WebSocket disconnected` 和 `WebSocket connected` 频繁交替，说明连接不稳定。

**原因：**

* 当前重连逻辑在 `onclose` 中立即重连，但没有清理旧的 WebSocket 实例

* 可能导致多个连接同时存在或连接状态混乱

* 缺少心跳检测机制

### 2. 桌面元素捕获 API 500 错误

`/api/desktop/element/capture` 返回 500 错误。

**原因：**

* 代码使用 `multiprocessing` 在多进程中运行捕获逻辑

* 但在异步环境 (aiohttp) 中使用 `loop.run_in_executor(None, ...)` 调用多进程函数会导致问题

* `multiprocessing.Queue` 在异步环境中可能无法正确工作

* 缺少异常处理和超时控制

## 修复方案

### 1. 修复 useWebSocket.ts

* 添加连接状态管理，避免重复连接

* 添加心跳检测 (ping/pong) 机制

* 优化重连逻辑，清理旧连接

* 添加连接超时处理

### 2. 修复 http\_server.py

* 修改 `_capture_desktop_element` 方法，使用线程池替代多进程

* 或者使用 `asyncio.subprocess` 替代 `multiprocessing`

* 添加更好的异常处理和日志记录

### 3. 修复 desktop\_capture\_visual.py

* 添加 `if __name__ == '__main__'` 保护

* 修复多进程在 Windows 下的兼容性问题

* 添加异常处理和错误返回

## 修改文件

1. `src/hooks/useWebSocket.ts` - WebSocket 连接稳定性
2. `python_engine/server/http_server.py` - API 异常处理
3. `python_engine/automation/desktop_capture_visual.py` - 多进程兼容性

