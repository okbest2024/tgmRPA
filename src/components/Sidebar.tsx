import { useState } from 'react';
import { Input, Tree, Badge, Collapse } from 'antd';
import {
  StarOutlined,
  StarFilled,
  GlobalOutlined,
  DesktopOutlined,
  KeyOutlined,
  DatabaseOutlined,
  FileExcelOutlined,
  BranchesOutlined,
  CodeOutlined,
  EyeOutlined,
  SyncOutlined,
  ClockCircleOutlined,
  MessageOutlined,
  RobotOutlined,
  PictureOutlined,
  DownOutlined,
  RightOutlined,
} from '@ant-design/icons';
import { useRPAStore, FlowStep } from '../store/rpaStore';

const { Panel } = Collapse;
const { Search } = Input;

// 指令分类数据结构
interface CommandCategory {
  key?: string;
  title?: string;
  icon?: React.ReactNode;
  children?: CommandCategory[];
  commandType?: string;
  isLeaf?: boolean;
  type?: 'divider';
}

// 指令库树形数据
const commandTreeData: CommandCategory[] = [
  {
    key: 'favorites',
    title: '我收藏的指令',
    icon: <StarOutlined style={{ color: '#faad14' }} />,
  },
  {
    key: 'recent',
    title: '已用的指令',
    icon: <ClockCircleOutlined style={{ color: '#8c8c8c' }} />,
  },
  {
    key: 'control',
    title: '控制流',
    icon: <BranchesOutlined style={{ color: '#262626' }} />,
    children: [
      { key: 'condition', title: '条件判断', icon: <EyeOutlined />, commandType: 'condition', isLeaf: true },
      { key: 'loop', title: '循环', icon: <SyncOutlined />, commandType: 'loop', isLeaf: true },
      { key: 'control.wait', title: '等待', icon: <ClockCircleOutlined />, commandType: 'control.wait', isLeaf: true },
      { key: 'control.stop', title: '停止', icon: <CodeOutlined />, commandType: 'control.stop', isLeaf: true },
    ],
  },
  {
    key: 'web',
    title: '网页自动化',
    icon: <GlobalOutlined style={{ color: '#1677ff' }} />,
    children: [
      { key: 'web.open', title: '打开网页', icon: <GlobalOutlined />, commandType: 'web.open', isLeaf: true },
      { key: 'web.click', title: '点击元素(web)', icon: <GlobalOutlined />, commandType: 'web.click', isLeaf: true },
      { key: 'web.type', title: '填写输入框(web)', icon: <GlobalOutlined />, commandType: 'web.type', isLeaf: true },
      { key: 'web.getText', title: '获取文本(web)', icon: <GlobalOutlined />, commandType: 'web.getText', isLeaf: true },
      { key: 'web.getAttribute', title: '获取元素属性(web)', icon: <GlobalOutlined />, commandType: 'web.getAttribute', isLeaf: true },
      { key: 'web.close', title: '关闭网页', icon: <GlobalOutlined />, commandType: 'web.close', isLeaf: true },
    ],
  },
  {
    key: 'desktop',
    title: '桌面软件自动化',
    icon: <DesktopOutlined style={{ color: '#722ed1' }} />,
    children: [
      { key: 'desktop.launch', title: '启动应用', icon: <DesktopOutlined />, commandType: 'desktop.launch', isLeaf: true },
      { key: 'desktop.close', title: '关闭应用', icon: <DesktopOutlined />, commandType: 'desktop.close', isLeaf: true },
      { key: 'desktop.attach', title: '绑定窗口', icon: <DesktopOutlined />, commandType: 'desktop.attach', isLeaf: true },
      { key: 'desktop.divider1', type: 'divider' as const },
      { key: 'desktop.click', title: '点击元素', icon: <DesktopOutlined />, commandType: 'desktop.click', isLeaf: true },
      { key: 'desktop.doubleClick', title: '双击元素', icon: <DesktopOutlined />, commandType: 'desktop.doubleClick', isLeaf: true },
      { key: 'desktop.rightClick', title: '右键点击', icon: <DesktopOutlined />, commandType: 'desktop.rightClick', isLeaf: true },
      { key: 'desktop.hover', title: '鼠标悬停在元素上', icon: <DesktopOutlined />, commandType: 'desktop.hover', isLeaf: true },
      { key: 'desktop.type', title: '输入文本', icon: <DesktopOutlined />, commandType: 'desktop.type', isLeaf: true },
      { key: 'desktop.clear', title: '清空输入框', icon: <DesktopOutlined />, commandType: 'desktop.clear', isLeaf: true },
      { key: 'desktop.getText', title: '获取文本', icon: <DesktopOutlined />, commandType: 'desktop.getText', isLeaf: true },
      { key: 'desktop.getAttribute', title: '获取元素属性', icon: <DesktopOutlined />, commandType: 'desktop.getAttribute', isLeaf: true },
      { key: 'desktop.divider2', type: 'divider' as const },
      { key: 'desktop.exists', title: '判断元素存在', icon: <DesktopOutlined />, commandType: 'desktop.exists', isLeaf: true },
      { key: 'desktop.wait', title: '等待元素', icon: <DesktopOutlined />, commandType: 'desktop.wait', isLeaf: true },
      { key: 'desktop.divider3', type: 'divider' as const },
      { key: 'desktop.activate', title: '激活窗口', icon: <DesktopOutlined />, commandType: 'desktop.activate', isLeaf: true },
      { key: 'desktop.maximize', title: '最大化窗口', icon: <DesktopOutlined />, commandType: 'desktop.maximize', isLeaf: true },
      { key: 'desktop.minimize', title: '最小化窗口', icon: <DesktopOutlined />, commandType: 'desktop.minimize', isLeaf: true },
      { key: 'desktop.restore', title: '恢复窗口', icon: <DesktopOutlined />, commandType: 'desktop.restore', isLeaf: true },
      { key: 'desktop.getWindowInfo', title: '获取窗口信息', icon: <DesktopOutlined />, commandType: 'desktop.getWindowInfo', isLeaf: true },
      { key: 'desktop.screenshot', title: '窗口截图', icon: <DesktopOutlined />, commandType: 'desktop.screenshot', isLeaf: true },
    ],
  },
  {
    key: 'mouse_keyboard',
    title: '鼠标键盘',
    icon: <KeyOutlined style={{ color: '#fa8c16' }} />,
    children: [
      { key: 'mouse.click', title: '鼠标点击', icon: <KeyOutlined />, commandType: 'mouse.click', isLeaf: true },
      { key: 'mouse.move', title: '鼠标移动', icon: <KeyOutlined />, commandType: 'mouse.move', isLeaf: true },
      { key: 'mouse.scroll', title: '鼠标滚动', icon: <KeyOutlined />, commandType: 'mouse.scroll', isLeaf: true },
      { key: 'keyboard.key', title: '按键', icon: <KeyOutlined />, commandType: 'keyboard.key', isLeaf: true },
      { key: 'keyboard.hotkey', title: '组合键', icon: <KeyOutlined />, commandType: 'keyboard.hotkey', isLeaf: true },
    ],
  },
  {
    key: 'element',
    title: '相似元素操作',
    icon: <PictureOutlined style={{ color: '#13c2c2' }} />,
    children: [
      { key: 'element.click', title: '点击相似元素', icon: <PictureOutlined />, commandType: 'element.click', isLeaf: true },
      { key: 'element.getText', title: '获取相似元素文本', icon: <PictureOutlined />, commandType: 'element.getText', isLeaf: true },
    ],
  },
  {
    key: 'ai',
    title: 'AI (工作流, LLM, OCR...)',
    icon: <RobotOutlined style={{ color: '#eb2f96' }} />,
    children: [
      { key: 'ai.ocr', title: 'OCR识别', icon: <RobotOutlined />, commandType: 'ai.ocr', isLeaf: true },
      { key: 'ai.llm', title: 'LLM对话', icon: <RobotOutlined />, commandType: 'ai.llm', isLeaf: true },
    ],
  },
  {
    key: 'data',
    title: '数据处理',
    icon: <DatabaseOutlined style={{ color: '#52c41a' }} />,
    children: [
      { key: 'data.setVariable', title: '设置变量', icon: <DatabaseOutlined />, commandType: 'data.setVariable', isLeaf: true },
      { key: 'data.getVariable', title: '获取变量', icon: <DatabaseOutlined />, commandType: 'data.getVariable', isLeaf: true },
      { key: 'data.concat', title: '拼接字符串', icon: <DatabaseOutlined />, commandType: 'data.concat', isLeaf: true },
      { key: 'data.parseJSON', title: '解析JSON', icon: <DatabaseOutlined />, commandType: 'data.parseJSON', isLeaf: true },
    ],
  },
  {
    key: 'excel',
    title: 'Excel / WPS表格',
    icon: <FileExcelOutlined style={{ color: '#52c41a' }} />,
    children: [
      { key: 'excel.open', title: '打开Excel', icon: <FileExcelOutlined />, commandType: 'excel.open', isLeaf: true },
      { key: 'excel.readCell', title: '读取单元格', icon: <FileExcelOutlined />, commandType: 'excel.readCell', isLeaf: true },
      { key: 'excel.writeCell', title: '写入单元格', icon: <FileExcelOutlined />, commandType: 'excel.writeCell', isLeaf: true },
      { key: 'excel.save', title: '保存Excel', icon: <FileExcelOutlined />, commandType: 'excel.save', isLeaf: true },
    ],
  },
  {
    key: 'dialog',
    title: '对话框',
    icon: <MessageOutlined style={{ color: '#faad14' }} />,
    children: [
      { key: 'dialog.message', title: '消息框', icon: <MessageOutlined />, commandType: 'dialog.message', isLeaf: true },
      { key: 'dialog.input', title: '输入框', icon: <MessageOutlined />, commandType: 'dialog.input', isLeaf: true },
      { key: 'dialog.confirm', title: '确认框', icon: <MessageOutlined />, commandType: 'dialog.confirm', isLeaf: true },
    ],
  },
  {
    key: 'system',
    title: '操作系统 (文件, 浏览器, 窗口...)',
    icon: <CodeOutlined style={{ color: '#595959' }} />,
    children: [
      { key: 'system.screenshot', title: '屏幕截图', icon: <PictureOutlined />, commandType: 'system.screenshot', isLeaf: true },
      { key: 'system.runProgram', title: '运行程序', icon: <CodeOutlined />, commandType: 'system.runProgram', isLeaf: true },
      { key: 'system.executeScript', title: '执行脚本', icon: <CodeOutlined />, commandType: 'system.executeScript', isLeaf: true },
    ],
  },
];

// 指令标签映射
const commandLabels: Record<string, string> = {
  'web.open': '打开网页',
  'web.click': '点击元素(web)',
  'web.type': '填写输入框(web)',
  'web.getText': '获取文本(web)',
  'web.close': '关闭网页',
  // 桌面软件自动化
  'desktop.launch': '启动应用',
  'desktop.close': '关闭应用',
  'desktop.attach': '绑定窗口',
  'desktop.click': '点击元素',
  'desktop.doubleClick': '双击元素',
  'desktop.rightClick': '右键点击',
  'desktop.hover': '鼠标悬停在元素上',
  'desktop.type': '输入文本',
  'desktop.clear': '清空输入框',
  'desktop.getText': '获取文本',
  'desktop.getAttribute': '获取元素属性',
  'desktop.exists': '判断元素存在',
  'desktop.wait': '等待元素',
  'desktop.activate': '激活窗口',
  'desktop.maximize': '最大化窗口',
  'desktop.minimize': '最小化窗口',
  'desktop.restore': '恢复窗口',
  'desktop.getWindowInfo': '获取窗口信息',
  'desktop.screenshot': '窗口截图',
  // 鼠标键盘
  'mouse.click': '鼠标点击',
  'mouse.move': '鼠标移动',
  'mouse.scroll': '鼠标滚动',
  'keyboard.key': '按键',
  'keyboard.hotkey': '组合键',
  // 数据处理
  'data.setVariable': '设置变量',
  'data.getVariable': '获取变量',
  'data.concat': '拼接字符串',
  'data.parseJSON': '解析JSON',
  // 控制流
  'control.wait': '等待',
  'control.stop': '停止',
  'condition': '条件判断',
  'loop': '循环',
};

export default function Sidebar() {
  const { addStep, steps } = useRPAStore();
  const [searchValue, setSearchValue] = useState('');
  const [expandedKeys, setExpandedKeys] = useState<string[]>(['control', 'web']);
  const [favorites, setFavorites] = useState<string[]>([]);
  
  // 处理拖拽开始
  const handleDragStart = (e: React.DragEvent, commandType: string, title: string) => {
    e.dataTransfer.setData('commandType', commandType);
    e.dataTransfer.setData('commandLabel', title);
    e.dataTransfer.effectAllowed = 'copy';
  };
  
  // 处理点击添加
  const handleCommandClick = (commandType: string, title: string) => {
    const newStep: FlowStep = {
      id: `step_${Date.now()}`,
      type: commandType,
      label: title,
      params: {},
    };
    
    // 找到合适的位置插入
    const endIndex = steps.findIndex(s => s.type === 'end');
    const insertIndex = endIndex > 0 ? endIndex : steps.length;
    
    const newSteps = [...steps];
    newSteps.splice(insertIndex, 0, newStep);
    useRPAStore.setState({ steps: newSteps });
  };
  
  // 切换收藏
  const toggleFavorite = (key: string, e: React.MouseEvent) => {
    e.stopPropagation();
    setFavorites(prev => 
      prev.includes(key) 
        ? prev.filter(k => k !== key)
        : [...prev, key]
    );
  };
  
  // 过滤树数据
  const filterTreeData = (data: CommandCategory[], search: string): CommandCategory[] => {
    if (!search) return data;
    
    return data.reduce((acc: CommandCategory[], item) => {
      const matchesSearch = item.title.toLowerCase().includes(search.toLowerCase());
      
      if (item.children) {
        const filteredChildren = filterTreeData(item.children, search);
        if (filteredChildren.length > 0 || matchesSearch) {
          acc.push({ ...item, children: filteredChildren });
        }
      } else if (matchesSearch) {
        acc.push(item);
      }
      
      return acc;
    }, []);
  };
  
  // 渲染树节点
  const renderTreeNode = (node: CommandCategory) => {
    const isFavorite = favorites.includes(node.key);
    
    if (node.isLeaf) {
      return (
        <div 
          className="command-tree-leaf"
          draggable
          onDragStart={(e) => handleDragStart(e, node.commandType!, node.title)}
          onClick={() => handleCommandClick(node.commandType!, node.title)}
        >
          <span className="command-icon">{node.icon}</span>
          <span className="command-title">{node.title}</span>
          <span 
            className={`favorite-btn ${isFavorite ? 'active' : ''}`}
            onClick={(e) => toggleFavorite(node.key, e)}
          >
            {isFavorite ? <StarFilled /> : <StarOutlined />}
          </span>
        </div>
      );
    }
    
    return (
      <span className="command-tree-node">
        <span className="command-icon">{node.icon}</span>
        <span className="command-title">{node.title}</span>
      </span>
    );
  };
  
  const filteredData = filterTreeData(commandTreeData, searchValue);
  
  return (
    <div className="sidebar">
      {/* 头部搜索 */}
      <div className="sidebar-header">
        <div className="sidebar-title">
          <span>指令</span>
          <Badge 
            count={commandTreeData.reduce((acc, cat) => acc + (cat.children?.length || 0), 0)} 
            style={{ backgroundColor: '#1677ff', fontSize: 10 }}
          />
        </div>
        <Search
          placeholder="搜索指令"
          value={searchValue}
          onChange={(e) => setSearchValue(e.target.value)}
          allowClear
          size="small"
          style={{ width: '100%' }}
        />
      </div>
      
      {/* 指令树 */}
      <div className="sidebar-content">
        <Tree
          treeData={filteredData}
          titleRender={renderTreeNode}
          expandedKeys={expandedKeys}
          onExpand={(keys) => setExpandedKeys(keys as string[])}
          selectable={false}
          showLine={{ showLeafIcon: false }}
          switcherIcon={({ expanded }) => 
            expanded ? <DownOutlined /> : <RightOutlined />
          }
        />
      </div>
      
      <style>{`
        .sidebar {
          height: 100%;
          display: flex;
          flex-direction: column;
          background: #fff;
        }
        
        .sidebar-header {
          padding: 12px;
          border-bottom: 1px solid #f0f0f0;
        }
        
        .sidebar-title {
          display: flex;
          align-items: center;
          justify-content: space-between;
          margin-bottom: 8px;
          font-weight: 500;
          font-size: 14px;
        }
        
        .sidebar-content {
          flex: 1;
          overflow-y: auto;
          padding: 8px 0;
        }
        
        .command-tree-node {
          display: flex;
          align-items: center;
          gap: 8px;
        }
        
        .command-tree-leaf {
          display: flex;
          align-items: center;
          gap: 8px;
          padding: 4px 8px;
          margin: 2px 0;
          border-radius: 4px;
          cursor: pointer;
          transition: all 0.2s;
        }
        
        .command-tree-leaf:hover {
          background: #e6f4ff;
        }
        
        .command-icon {
          font-size: 14px;
          color: #595959;
        }
        
        .command-title {
          flex: 1;
          font-size: 13px;
          color: #262626;
        }
        
        .favorite-btn {
          opacity: 0;
          color: #bfbfbf;
          transition: all 0.2s;
          cursor: pointer;
        }
        
        .command-tree-leaf:hover .favorite-btn {
          opacity: 1;
        }
        
        .favorite-btn.active {
          opacity: 1;
          color: #faad14;
        }
        
        .favorite-btn:hover {
          color: #faad14;
        }
        
        /* 覆盖Ant Design Tree样式 */
        .sidebar .ant-tree {
          background: transparent;
        }
        
        .sidebar .ant-tree-treenode {
          padding: 2px 0;
        }
        
        .sidebar .ant-tree-node-content-wrapper {
          padding: 4px 8px;
          border-radius: 4px;
        }
        
        .sidebar .ant-tree-node-content-wrapper:hover {
          background: #f5f5f5;
        }
        
        .sidebar .ant-tree-switcher {
          line-height: 24px;
        }
      `}</style>
    </div>
  );
}
