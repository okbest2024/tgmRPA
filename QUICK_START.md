# 快速启动指南

## 1. 环境要求

- **Node.js** 18+ 
- **Python** 3.10+
- **Windows** 10/11 (桌面自动化需要)
- **Chrome浏览器** (网页自动化需要)

## 2. 安装依赖

### 2.1 前端依赖
```bash
cd 影刀kimi25
npm install
```

### 2.2 Python依赖
```bash
pip install aiohttp aiohttp-cors playwright uiautomation pyautogui pillow pywin32 psutil opencv-python

# 安装浏览器
playwright install chromium
```

## 3. 启动服务

### 方式一：使用启动脚本
```bash
# 启动前端+后端
start_all.bat

# 或单独启动
start.bat          # 前端
start_engine.bat   # 后端
```

### 方式二：手动启动
```bash
# 终端1 - 前端
cd 影刀kimi25
npm run dev

# 终端2 - 后端
cd 影刀kimi25/python_engine
python main.py
```

## 4. 访问应用

打开浏览器访问: http://localhost:5173

## 5. 测试功能

### 5.1 测试桌面元素捕获
1. 打开QQ音乐或其他Windows应用
2. 在RPA Studio中创建流程
3. 添加"点击元素"指令
4. 点击"捕获新元素"
5. 按 Ctrl+Shift+点击 目标元素

### 5.2 测试AI功能
1. 捕获元素后打开元素编辑器
2. 切换到"AI优化"标签页
3. 查看稳定性评估
4. 点击"生成建议"获取AI定位器

## 6. 开发调试

### 6.1 前端调试
- Vite热重载已启用
- 修改代码自动刷新
- React DevTools可用

### 6.2 后端调试
```bash
# 查看日志
python_engine/rpa_engine.log

# 调试模式
python python_engine/main.py --debug
```

## 7. 构建部署

```bash
# 前端构建
npm run build

# 构建输出在 dist/ 目录
```

## 8. 常见问题

### Q: 端口被占用
**A**: 修改 `python_engine/main.py` 中的端口或关闭占用程序

### Q: UIAutomation导入失败
**A**: 
```bash
pip install uiautomation
# 或在管理员PowerShell中:
pip install --upgrade uiautomation
```

### Q: 元素捕获无响应
**A**: 
1. 检查是否以管理员权限运行
2. 检查Windows UI Automation服务
3. 查看日志文件 `rpa_engine.log`

## 9. 项目结构速览

```
关键文件:
├── src/components/ElementEditorYingdao.tsx  # 元素编辑器
├── src/components/DesktopClickConfig.tsx    # 桌面点击配置
├── src/store/rpaStore.ts                    # 状态管理
├── python_engine/server/http_server.py      # API服务器
├── python_engine/automation/                # AI自动化模块
└── DEVELOPMENT_GUIDE.md                     # 详细开发文档
```

## 10. 下一步

1. 阅读 `DEVELOPMENT_GUIDE.md` 了解详细架构
2. 查看 `examples/` 中的示例流程
3. 尝试创建自己的RPA流程

---

**提示**: 如遇问题请查看 `DEVELOPMENT_GUIDE.md` 第9章常见问题
