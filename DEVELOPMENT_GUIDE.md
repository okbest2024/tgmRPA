# RPA Studio 开发指南

> 本文档旨在帮助AI开发者理解和重现这个影刀RPA风格的自动化系统

## 1. 项目概述

### 1.1 项目简介
这是一个基于影刀RPA设计理念的机器人流程自动化(RPA)系统，包含：
- **前端**: React + TypeScript + Ant Design 可视化流程编辑器
- **后端**: Python + aiohttp 执行引擎
- **核心能力**: 网页自动化、桌面自动化、AI智能元素捕获

### 1.2 核心功能
1. **可视化流程编排** - 拖拽式流程设计器
2. **网页自动化** - 基于Playwright的浏览器控制
3. **桌面自动化** - 基于UIAutomation的Windows程序控制
4. **AI智能元素捕获** - 多策略元素定位、稳定性评估、智能修复

## 2. 技术栈

### 2.1 前端技术栈
```
- React 18 + TypeScript
- Vite (构建工具)
- Ant Design 5 (UI组件库)
- Zustand (状态管理)
- ReactFlow (流程图编辑器)
```

### 2.2 后端技术栈
```
- Python 3.10+
- aiohttp (HTTP服务器)
- Playwright (网页自动化)
- uiautomation (Windows UI自动化)
- pyautogui (鼠标键盘控制)
- Pillow (图像处理)
```

## 3. 项目结构

```
影刀kimi25/
├── src/                          # 前端源代码
│   ├── components/               # React组件
│   │   ├── DesktopClickConfig.tsx    # 桌面点击配置
│   │   ├── ElementEditorYingdao.tsx  # 影刀风格元素编辑器
│   │   ├── FlowEditor.tsx            # 流程编辑器
│   │   ├── NodeConfigModal.tsx       # 节点配置弹窗
│   │   ├── Sidebar.tsx               # 侧边栏
│   │   ├── Toolbar.tsx               # 工具栏
│   │   └── ...
│   ├── store/
│   │   └── rpaStore.ts          # Zustand状态管理
│   ├── App.tsx                  # 主应用组件
│   └── main.tsx                 # 入口文件
│
├── python_engine/               # Python后端
│   ├── server/
│   │   └── http_server.py      # HTTP API服务器
│   ├── automation/              # 自动化模块
│   │   ├── __init__.py
│   │   ├── ai_locator_engine.py       # AI定位器引擎
│   │   ├── anchor_locator.py          # 锚点定位系统
│   │   ├── desktop_automation.py      # 桌面自动化
│   │   ├── desktop_capture_visual.py  # 可视化桌面捕获
│   │   ├── desktop_element_capturer.py # 元素捕获器
│   │   ├── element_repair_engine.py   # 元素修复引擎
│   │   ├── similar_element_detector.py # 相似元素检测
│   │   ├── stability_evaluator.py     # 稳定性评估器
│   │   ├── web_automation.py          # 网页自动化
│   │   └── mouse_keyboard.py          # 鼠标键盘控制
│   └── main.py                 # 后端入口
│
├── docs/                        # 文档
├── examples/                    # 示例流程JSON
├── dist/                        # 前端构建输出
├── package.json                 # Node依赖
├── tsconfig.json               # TypeScript配置
└── vite.config.ts              # Vite配置
```

## 4. 核心模块详解

### 4.1 前端核心组件

#### 4.1.1 ElementEditorYingdao.tsx
**功能**: 影刀风格的元素编辑器

**关键特性**:
- 三种选择器模式：智能选择器、XPath、锚点定位
- AI优化标签页：稳定性评估、定位器建议
- 实时校验：屏幕红框高亮
- 自动修复：AI修复失效元素

**核心State**:
```typescript
const [selectorMode, setSelectorMode] = useState<'default' | 'automationId' | 'name' | 'xpath' | 'cv'>('default');
const [aiLocatorSuggestions, setAiLocatorSuggestions] = useState<any[]>([]);
const [stabilityReport, setStabilityReport] = useState<any>(null);
```

**关键方法**:
- `analyzeElementWithAI()` - AI分析元素
- `handleAIOptimize()` - AI优化定位器
- `handleValidate()` - 校验元素（带屏幕高亮）
- `handleRepair()` - AI修复元素

#### 4.1.2 DesktopClickConfig.tsx
**功能**: 桌面点击指令配置面板

**关键特性**:
- Tab切换：常规/元素库/高级/错误处理
- 元素捕获：调用后端API捕获桌面元素
- 元素选择：从元素库选择已捕获元素

**核心方法**:
- `handleCaptureDesktopElement()` - 捕获桌面元素
- `handleValidateElement()` - 校验元素（红框高亮）
- `handleRepairElement()` - AI修复

#### 4.1.3 rpaStore.ts
**功能**: 全局状态管理

**核心State**:
```typescript
interface RPAState {
  flow: FlowStep[];                    // 流程步骤
  elementLibrary: ElementDefinition[]; // 元素库
  variables: Variable[];               // 变量列表
  executionStatus: ExecutionStatus;    // 执行状态
  logs: LogEntry[];                    // 日志
}
```

### 4.2 后端核心模块

#### 4.2.1 AI定位器引擎 (ai_locator_engine.py)
**功能**: 智能生成元素定位策略

**核心类**:
```python
class AILocatorEngine:
    def generate_locators(self, element_data: Dict) -> List[LocatorCandidate]:
        """生成候选定位器列表"""
        
    def recommend_locator(self, element_data: Dict) -> Optional[LocatorCandidate]:
        """推荐最优定位器"""
```

**定位器类型** (按稳定性排序):
1. `AUTOMATION_ID` - Automation ID定位（最稳定）
2. `NAME` - 名称/文本定位
3. `COMPOSITE` - 多属性组合
4. `XPATH` - XPath路径
5. `CV_IMAGE` - 图像识别
6. `COORDINATE` - 坐标定位（最不推荐）

**动态属性检测模式**:
```python
DYNAMIC_PATTERNS = [
    r'^[a-f0-9]{8,}$',      # 16进制哈希
    r'.*\d{10,}.*',         # 时间戳
    r'.*[a-f0-9]{8}-.*',    # UUID
    r'^dynamic-.*',         # 动态前缀
]
```

#### 4.2.2 稳定性评估器 (stability_evaluator.py)
**功能**: 评估元素定位规则的稳定性

**评估维度**:
- 属性稳定性（ID > Name > Class）
- 结构稳定性（路径深度、兄弟元素数）
- 动态性风险（是否包含时间戳/随机字符串）
- 历史稳定性（过往失效记录）

**评分等级**:
- `EXCELLENT` (>=0.9) - 极稳定
- `GOOD` (0.8-0.9) - 很稳定
- `MODERATE` (0.6-0.8) - 较稳定
- `POOR` (0.4-0.6) - 稳定性低
- `UNSTABLE` (<0.4) - 极不稳定

#### 4.2.3 锚点定位系统 (anchor_locator.py)
**功能**: 通过稳定锚点辅助定位目标元素

**核心概念**:
- 锚点(Anchor): 相对稳定的邻近元素
- 相对位置: LEFT/RIGHT/ABOVE/BELOW/NEARBY

**使用场景**:
- 目标元素有动态ID
- 目标元素难以唯一标识
- 需要提高定位容错性

**核心方法**:
```python
def recommend_anchors(target, candidates) -> List[AnchorInfo]:
    """为目标推荐锚点"""

def analyze_anchor_necessity(element) -> Dict:
    """分析是否需要锚点辅助"""
```

#### 4.2.4 元素修复引擎 (element_repair_engine.py)
**功能**: 当元素失效时自动修复

**修复策略**:
1. 模糊化匹配（精确→包含）
2. 组合属性定位（多属性联合）
3. 简化路径（减少层级依赖）
4. 启用CV后备（图像识别）

#### 4.2.5 桌面元素捕获器 (desktop_element_capturer.py)
**功能**: Windows桌面程序元素捕获

**捕获模式**:
- 标准模式: UIAutomation遍历
- 深度模式: 深层控件探测
- CV模式: 图像识别

**高亮显示**:
```python
def highlight_element(self, element_data, duration=3.0, flash_count=3):
    """屏幕红框闪烁高亮"""
    # 使用Win32 API创建置顶半透明窗口
```

## 5. HTTP API接口

### 5.1 基础API
```
GET  /api/status                    # 服务器状态
POST /api/flow/execute              # 执行流程
POST /api/flow/stop                 # 停止流程
GET  /api/commands                  # 获取指令列表
```

### 5.2 元素捕获API
```
POST /api/element/capture           # 捕获网页元素
POST /api/desktop/element/capture   # 捕获桌面元素
POST /api/desktop/element/validate  # 校验元素（带高亮）
POST /api/desktop/element/repair    # AI修复元素
POST /api/desktop/element/highlight # 屏幕高亮元素
```

### 5.3 AI增强API
```
POST /api/element/ai/locators       # AI生成定位器建议
POST /api/element/ai/stability      # 评估元素稳定性
POST /api/element/ai/similar        # 检测相似元素
POST /api/element/ai/anchor/recommend    # 推荐锚点
POST /api/element/ai/anchor/analyze      # 分析锚点必要性
```

## 6. 数据类型定义

### 6.1 元素定义 (ElementDefinition)
```typescript
interface ElementDefinition {
  id: string;
  name: string;
  selector: string;
  selectorType: 'css' | 'xpath' | 'id' | 'name' | 'desktop' | 'automationId' | 'default' | 'cv' | 'composite';
  tagName: string;
  attributes?: Record<string, any>;
  boundingRectangle?: {
    left: number;
    top: number;
    width: number;
    height: number;
  };
  elementType?: 'web' | 'desktop';
  capturedAt?: number;
  locatorSuggestions?: Array<{
    type: string;
    value: string;
    priority: string;
  }>;
}
```

### 6.2 流程步骤 (FlowStep)
```typescript
interface FlowStep {
  id: string;
  type: string;           // 指令类型：desktop.click, web.open等
  label: string;
  params: Record<string, any>;
  description?: string;
  children?: FlowStep[];  // 子步骤（用于条件/循环）
}
```

## 7. 开发步骤

### 7.1 环境搭建
```bash
# 前端依赖
npm install

# Python依赖
pip install aiohttp playwright uiautomation pyautogui pillow pywin32 psutil
playwright install
```

### 7.2 启动开发环境
```bash
# 启动前端（Vite dev server）
npm run dev

# 启动后端（Python HTTP server）
cd python_engine
python main.py
```

### 7.3 开发新功能

#### 添加新的AI模块:
1. 在 `python_engine/automation/` 创建模块
2. 导出到 `python_engine/automation/__init__.py`
3. 在 `http_server.py` 添加API路由
4. 前端组件调用API

#### 添加新的前端组件:
1. 在 `src/components/` 创建TSX文件
2. 在 `rpaStore.ts` 添加相关状态
3. 在父组件中引入使用

## 8. 关键技术实现

### 8.1 屏幕红框高亮
使用Win32 API创建置顶半透明窗口：
```python
# WS_EX_TOPMOST | WS_EX_TRANSPARENT | WS_EX_LAYERED
hwnd = win32gui.CreateWindowEx(
    win32con.WS_EX_TOPMOST | win32con.WS_EX_TRANSPARENT | win32con.WS_EX_LAYERED,
    "RPA_Highlight_Window",
    "",
    win32con.WS_POPUP | win32con.WS_VISIBLE,
    left, top, width, height,
    None, None, hInstance, None
)
# 绘制红色边框
win32gui.Rectangle(hdc, 0, 0, width, height)
```

### 8.2 元素稳定性评估
启发式评分算法：
```python
def evaluate(self, feature, candidate):
    score = candidate.confidence
    
    # 动态属性惩罚
    if feature.has_dynamic_id:
        score -= 0.4
    
    # 路径深度惩罚
    if feature.path_depth > 6:
        score -= 0.1
    
    return max(0.0, min(1.0, score))
```

### 8.3 相似元素检测
特征匹配算法：
```python
def detect_similar_elements(samples, candidates):
    # 1. 分析共同特征
    common_features = analyze_common_features(samples)
    
    # 2. 生成通用规则
    generic_rules = generate_generic_rules(common_features)
    
    # 3. 匹配候选元素
    matches = find_matching_elements(best_rule, candidates)
```

## 9. 常见问题

### Q: 元素捕获失败
**A**: 检查：
1. Windows API是否可用（pywin32是否安装）
2. UIAutomation是否正确初始化
3. 是否以管理员权限运行

### Q: 高亮显示不生效
**A**: 检查：
1. Win32窗口是否正确创建
2. 窗口句柄是否有效
3. 是否被其他窗口遮挡

### Q: AI模块导入失败
**A**: 检查：
1. Python路径是否正确设置
2. 所有依赖是否安装
3. 模块间循环导入问题

## 10. 扩展建议

1. **大语言模型集成** - 用LLM理解界面语义
2. **端到端视觉定位** - 训练视觉模型直接定位元素
3. **联邦学习** - 多机器人协作优化定位策略
4. **跨平台支持** - 支持macOS和Linux

---

**文档版本**: 1.0  
**最后更新**: 2026-02-04  
**作者**: AI Developer
