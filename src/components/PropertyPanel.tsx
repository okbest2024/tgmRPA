import React, { useState } from 'react';
import { Tabs, Tree, Input, Button, Empty, Badge, Tooltip, List, Tag } from 'antd';
import {
  FileTextOutlined,
  DatabaseOutlined,
  HistoryOutlined,
  SearchOutlined,
  PlusOutlined,
  DeleteOutlined,
  EditOutlined,
  GlobalOutlined,
  DesktopOutlined,
  KeyOutlined,
  CodeOutlined,
  EyeOutlined,
  SyncOutlined,
  CaretRightOutlined,
  CaretDownOutlined,
  FolderOutlined,
  FileOutlined,
} from '@ant-design/icons';
import { useRPAStore, FlowStep, Variable, LogEntry } from '../store/rpaStore';

const { TabPane } = Tabs;
const { Search } = Input;

// 步骤图标映射
const stepIconMap: Record<string, React.ReactNode> = {
  'start': <CaretRightOutlined style={{ color: '#52c41a' }} />,
  'end': <CodeOutlined style={{ color: '#f5222d' }} />,
  // Web自动化
  'web.open': <GlobalOutlined style={{ color: '#1677ff' }} />,
  'web.click': <GlobalOutlined style={{ color: '#1677ff' }} />,
  'web.type': <GlobalOutlined style={{ color: '#1677ff' }} />,
  'web.getText': <GlobalOutlined style={{ color: '#1677ff' }} />,
  'web.close': <GlobalOutlined style={{ color: '#1677ff' }} />,
  // 桌面软件自动化
  'desktop.launch': <DesktopOutlined style={{ color: '#722ed1' }} />,
  'desktop.close': <DesktopOutlined style={{ color: '#722ed1' }} />,
  'desktop.attach': <DesktopOutlined style={{ color: '#722ed1' }} />,
  'desktop.click': <DesktopOutlined style={{ color: '#722ed1' }} />,
  'desktop.doubleClick': <DesktopOutlined style={{ color: '#722ed1' }} />,
  'desktop.rightClick': <DesktopOutlined style={{ color: '#722ed1' }} />,
  'desktop.hover': <DesktopOutlined style={{ color: '#722ed1' }} />,
  'desktop.type': <DesktopOutlined style={{ color: '#722ed1' }} />,
  'desktop.clear': <DesktopOutlined style={{ color: '#722ed1' }} />,
  'desktop.getText': <DesktopOutlined style={{ color: '#722ed1' }} />,
  'desktop.getAttribute': <DesktopOutlined style={{ color: '#722ed1' }} />,
  'desktop.exists': <DesktopOutlined style={{ color: '#722ed1' }} />,
  'desktop.wait': <DesktopOutlined style={{ color: '#722ed1' }} />,
  'desktop.activate': <DesktopOutlined style={{ color: '#722ed1' }} />,
  'desktop.maximize': <DesktopOutlined style={{ color: '#722ed1' }} />,
  'desktop.minimize': <DesktopOutlined style={{ color: '#722ed1' }} />,
  'desktop.restore': <DesktopOutlined style={{ color: '#722ed1' }} />,
  'desktop.getWindowInfo': <DesktopOutlined style={{ color: '#722ed1' }} />,
  'desktop.screenshot': <DesktopOutlined style={{ color: '#722ed1' }} />,
  // 鼠标键盘
  'mouse.click': <KeyOutlined style={{ color: '#fa8c16' }} />,
  'keyboard.key': <KeyOutlined style={{ color: '#fa8c16' }} />,
  // 控制流
  'condition': <EyeOutlined style={{ color: '#faad14' }} />,
  'loop': <SyncOutlined style={{ color: '#eb2f96' }} />,
};

// 递归构建流程树数据
const buildFlowTreeData = (steps: FlowStep[]): any[] => {
  return steps.map((step, index) => {
    const icon = stepIconMap[step.type] || <CodeOutlined />;
    const hasChildren = step.children && step.children.length > 0;
    
    return {
      key: step.id,
      title: (
        <span className="flow-tree-node">
          <span className="node-icon">{icon}</span>
          <span className="node-title">{step.label}</span>
        </span>
      ),
      children: hasChildren ? buildFlowTreeData(step.children!) : undefined,
      isLeaf: !hasChildren,
    };
  });
};

// 日志级别颜色
const logLevelColors: Record<string, string> = {
  info: '#1677ff',
  warn: '#faad14',
  error: '#f5222d',
  success: '#52c41a',
};

// 日志级别标签
const logLevelLabels: Record<string, string> = {
  info: '信息',
  warn: '警告',
  error: '错误',
  success: '成功',
};

export default function PropertyPanel() {
  const { 
    steps, 
    selectedStepId, 
    setSelectedStepId,
    variables, 
    logs,
    expandedStepIds,
    toggleStepExpanded,
  } = useRPAStore();
  
  const [activeTab, setActiveTab] = useState('flow');
  const [searchValue, setSearchValue] = useState('');
  const [editingVariable, setEditingVariable] = useState<string | null>(null);
  
  // 处理树节点选择
  const handleTreeSelect = (selectedKeys: React.Key[]) => {
    if (selectedKeys.length > 0) {
      setSelectedStepId(selectedKeys[0] as string);
    }
  };
  
  // 格式化变量值显示
  const formatVariableValue = (value: any, type: string) => {
    if (value === null || value === undefined) return 'null';
    if (type === 'string') return `"${value}"`;
    if (type === 'list') return `[${value.length}项]`;
    if (type === 'dict') return `{${Object.keys(value).length}键}`;
    return String(value);
  };
  
  // 格式化时间戳
  const formatTime = (timestamp: number) => {
    const date = new Date(timestamp);
    return date.toLocaleTimeString('zh-CN', { 
      hour12: false,
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
    });
  };
  
  // 过滤日志
  const filteredLogs = logs.filter(log => 
    log.message.toLowerCase().includes(searchValue.toLowerCase())
  );
  
  return (
    <div className="property-panel">
      <Tabs 
        activeKey={activeTab} 
        onChange={setActiveTab}
        type="card"
        size="small"
        className="property-tabs"
      >
        {/* 流程 Tab */}
        <TabPane 
          tab={<span><FileTextOutlined /> 流程</span>} 
          key="flow"
        >
          <div className="tab-content">
            <div className="panel-header">
              <span className="panel-title">流程结构</span>
              <span className="panel-count">{steps.length} 个步骤</span>
            </div>
            <Tree
              treeData={buildFlowTreeData(steps)}
              selectedKeys={selectedStepId ? [selectedStepId] : []}
              onSelect={handleTreeSelect}
              expandedKeys={expandedStepIds}
              onExpand={(keys) => {
                keys.forEach(key => {
                  if (!expandedStepIds.includes(key as string)) {
                    toggleStepExpanded(key as string);
                  }
                });
                expandedStepIds.forEach(key => {
                  if (!keys.includes(key)) {
                    toggleStepExpanded(key);
                  }
                });
              }}
              showLine={{ showLeafIcon: false }}
              defaultExpandAll
            />
          </div>
        </TabPane>
        
        {/* 变量 Tab */}
        <TabPane 
          tab={<span><DatabaseOutlined /> 变量</span>} 
          key="variables"
        >
          <div className="tab-content">
            <div className="panel-header">
              <span className="panel-title">全局变量</span>
              <Button 
                type="primary" 
                size="small" 
                icon={<PlusOutlined />}
                onClick={() => {
                  // 添加变量功能
                }}
              >
                添加
              </Button>
            </div>
            
            {variables.length === 0 ? (
              <Empty 
                description="暂无变量" 
                image={Empty.PRESENTED_IMAGE_SIMPLE}
              />
            ) : (
              <div className="variable-list">
                {variables.map((variable) => (
                  <div key={variable.name} className="variable-item">
                    <div className="variable-info">
                      <span className="variable-name">{variable.name}</span>
                      <Tag color="blue">{variable.type}</Tag>
                    </div>
                    <div className="variable-value">
                      {formatVariableValue(variable.value, variable.type)}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </TabPane>
        
        {/* 日志 Tab */}
        <TabPane 
          tab={<span><HistoryOutlined /> 运行日志</span>} 
          key="logs"
        >
          <div className="tab-content">
            <div className="panel-header">
              <Search
                placeholder="搜索日志"
                value={searchValue}
                onChange={(e) => setSearchValue(e.target.value)}
                allowClear
                size="small"
                style={{ flex: 1 }}
              />
              <Button 
                size="small"
                onClick={() => useRPAStore.getState().clearLogs()}
              >
                清空
              </Button>
            </div>
            
            {filteredLogs.length === 0 ? (
              <Empty 
                description="暂无日志" 
                image={Empty.PRESENTED_IMAGE_SIMPLE}
              />
            ) : (
              <div className="log-list">
                {filteredLogs.map((log) => (
                  <div key={log.id} className={`log-item log-${log.level}`}>
                    <div className="log-header">
                      <Tag 
                        color={logLevelColors[log.level]}
                      >
                        {logLevelLabels[log.level]}
                      </Tag>
                      <span className="log-time">{formatTime(log.timestamp)}</span>
                    </div>
                    <div className="log-message">{log.message}</div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </TabPane>
      </Tabs>
      
      <style>{`
        .property-panel {
          height: 100%;
          display: flex;
          flex-direction: column;
          background: #fff;
        }
        
        .property-tabs {
          flex: 1;
          display: flex;
          flex-direction: column;
        }
        
        .property-tabs .ant-tabs-nav {
          margin-bottom: 0;
          padding: 0 8px;
          background: #fafafa;
          border-bottom: 1px solid #e8e8e8;
        }
        
        .property-tabs .ant-tabs-content {
          flex: 1;
          overflow: hidden;
        }
        
        .property-tabs .ant-tabs-tabpane {
          height: 100%;
          overflow: hidden;
        }
        
        .tab-content {
          height: 100%;
          display: flex;
          flex-direction: column;
          padding: 12px;
        }
        
        .panel-header {
          display: flex;
          align-items: center;
          justify-content: space-between;
          margin-bottom: 12px;
          padding-bottom: 8px;
          border-bottom: 1px solid #f0f0f0;
        }
        
        .panel-title {
          font-weight: 500;
          font-size: 13px;
          color: #262626;
        }
        
        .panel-count {
          font-size: 12px;
          color: #8c8c8c;
        }
        
        /* 流程树样式 */
        .flow-tree-node {
          display: flex;
          align-items: center;
          gap: 6px;
        }
        
        .node-icon {
          font-size: 12px;
        }
        
        .node-title {
          font-size: 12px;
        }
        
        /* 变量列表样式 */
        .variable-list {
          flex: 1;
          overflow-y: auto;
        }
        
        .variable-item {
          padding: 8px 12px;
          border-bottom: 1px solid #f0f0f0;
          cursor: pointer;
          transition: background 0.2s;
        }
        
        .variable-item:hover {
          background: #f5f5f5;
        }
        
        .variable-info {
          display: flex;
          align-items: center;
          justify-content: space-between;
          margin-bottom: 4px;
        }
        
        .variable-name {
          font-weight: 500;
          font-size: 13px;
          color: #262626;
        }
        
        .variable-value {
          font-size: 12px;
          color: #595959;
          font-family: monospace;
          word-break: break-all;
        }
        
        /* 日志列表样式 */
        .log-list {
          flex: 1;
          overflow-y: auto;
          display: flex;
          flex-direction: column;
          gap: 8px;
        }
        
        .log-item {
          padding: 8px 12px;
          border-radius: 4px;
          background: #fafafa;
          border-left: 3px solid #d9d9d9;
        }
        
        .log-item.log-info {
          border-left-color: #1677ff;
          background: #e6f4ff;
        }
        
        .log-item.log-warn {
          border-left-color: #faad14;
          background: #fffbe6;
        }
        
        .log-item.log-error {
          border-left-color: #f5222d;
          background: #fff1f0;
        }
        
        .log-item.log-success {
          border-left-color: #52c41a;
          background: #f6ffed;
        }
        
        .log-header {
          display: flex;
          align-items: center;
          justify-content: space-between;
          margin-bottom: 4px;
        }
        
        .log-time {
          font-size: 11px;
          color: #8c8c8c;
        }
        
        .log-message {
          font-size: 12px;
          color: #262626;
          word-break: break-all;
        }
        
        /* 覆盖Ant Design Tree样式 */
        .property-panel .ant-tree {
          background: transparent;
          font-size: 12px;
        }
        
        .property-panel .ant-tree-treenode {
          padding: 2px 0;
        }
        
        .property-panel .ant-tree-node-content-wrapper {
          padding: 2px 4px;
        }
      `}</style>
    </div>
  );
}
