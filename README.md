# RPA Automation Studio

影刀RPA的同类产品 - 功能完整的机器人流程自动化平台

## 功能特性

### 核心功能（对标影刀RPA）

| 功能模块 | 描述 | 状态 |
|---------|------|------|
| 可视化流程编辑器 | 拖拽式流程设计，支持多种节点类型 | ✅ |
| 流程录制 | 录制用户操作自动生成流程 | ✅ |
| 网页自动化 | 基于Playwright的网页操作 | ✅ |
| 桌面自动化 | Windows桌面应用自动化 | ✅ |
| 鼠标键盘控制 | 精确的鼠标键盘模拟 | ✅ |
| Excel处理 | 读写Excel文件 | ✅ |
| 变量管理 | 流程变量和数据传递 | ✅ |
| 条件判断 | if/else分支控制 | ✅ |
| 循环控制 | for/while循环 | ✅ |
| 实时执行监控 | 查看执行状态和日志 | ✅ |

### 支持的指令类型

#### 网页自动化
- 打开网页
- 点击元素
- 输入文本
- 获取文本/属性
- 等待元素
- 滚动页面
- 关闭网页

#### 桌面软件自动化
- 启动应用
- 点击元素
- 输入文本
- 获取文本
- 等待元素
- 窗口管理

#### 鼠标键盘
- 鼠标点击/移动/滚动
- 键盘按键/组合键

#### 数据处理
- 变量设置/获取
- 字符串拼接
- 列表操作
- JSON解析

#### Excel处理
- 打开/保存Excel
- 读取/写入单元格

#### 系统操作
- 屏幕截图
- 执行Python脚本
- 运行程序

## 技术架构

```
┌─────────────────────────────────────────────────────────────┐
│                      前端 (Frontend)                         │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  React + TypeScript + React Flow (可视化编辑器)      │   │
│  │  Ant Design (UI组件) + Zustand (状态管理)           │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
                              │
                         WebSocket / HTTP
                              │
┌─────────────────────────────────────────────────────────────┐
│                     Python执行引擎                           │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐  │
│  │  RPA Engine  │  │  Command Sys │  │ Action Recorder  │  │
│  └──────────────┘  └──────────────┘  └──────────────────┘  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐  │
│  │ Web Auto     │  │ Desktop Auto │  │ Mouse/Keyboard   │  │
│  │ (Playwright) │  │(UIAutomation)│  │   (PyAutoGUI)    │  │
│  └──────────────┘  └──────────────┘  └──────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

## 快速开始

### 环境要求

- Python 3.8+
- Node.js 16+
- Windows 10/11 (桌面自动化功能)

### 安装步骤

1. **克隆项目**
```bash
cd rpa-automation-studio
```

2. **安装Python依赖**
```bash
cd python_engine
python -m venv venv
venv\Scripts\activate  # Windows
pip install -r requirements.txt
```

3. **安装前端依赖**
```bash
npm install
```

### 启动项目

**方式1：使用启动脚本（推荐）**
```bash
start.bat
```

**方式2：手动启动**

1. 启动Python执行引擎
```bash
cd python_engine
venv\Scripts\activate
python main.py
```

2. 启动前端开发服务器
```bash
npm run dev
```

3. 打开浏览器访问 `http://localhost:5173`

## 使用指南

### 创建流程

1. 从左侧指令库拖拽指令到画布
2. 连接节点形成流程
3. 点击节点配置参数
4. 点击"执行"按钮运行流程

### 录制操作

1. 点击"录制"按钮开始录制
2. 执行你想要自动化的操作
3. 再次点击"录制"按钮停止
4. 录制的操作会自动转换为流程

### 执行流程

- 点击"执行"按钮运行整个流程
- 点击"暂停"按钮暂停执行
- 点击"恢复"按钮继续执行
- 点击"停止"按钮停止执行

## 项目结构

```
rpa-automation-studio/
├── src/                        # 前端源代码
│   ├── components/            # React组件
│   ├── store/                 # 状态管理
│   ├── hooks/                 # 自定义Hooks
│   └── main.tsx               # 入口文件
├── python_engine/             # Python执行引擎
│   ├── core/                  # 核心模块
│   │   ├── engine.py          # 执行引擎
│   │   ├── variables.py       # 变量管理
│   │   ├── commands.py        # 指令系统
│   │   └── recorder.py        # 操作录制
│   ├── automation/            # 自动化模块
│   │   ├── web_automation.py  # 网页自动化
│   │   ├── desktop_automation.py # 桌面自动化
│   │   └── mouse_keyboard.py  # 鼠标键盘控制
│   ├── server/                # 服务器模块
│   │   ├── websocket_server.py
│   │   └── http_server.py
│   ├── main.py                # 引擎入口
│   └── requirements.txt       # Python依赖
├── package.json               # Node依赖
├── tsconfig.json              # TypeScript配置
├── vite.config.ts             # Vite配置
├── start.bat                  # Windows启动脚本
└── README.md                  # 项目说明
```

## 开发计划

- [x] 项目架构设计
- [x] 核心执行引擎
- [x] 可视化编辑器
- [x] 元素捕获系统
- [x] 指令系统
- [x] 流程录制功能
- [x] 变量和数据管理
- [ ] 图像识别功能
- [ ] OCR文字识别
- [ ] 应用市场/指令商店
- [ ] 定时任务调度
- [ ] 流程版本管理
- [ ] 团队协作功能

## 许可证

MIT License

## 致谢

本项目参考了影刀RPA的设计理念，致力于打造一款开源的RPA自动化工具。
