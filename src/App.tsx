import { Layout } from 'antd';
import FlowEditor from './components/FlowEditor';
import Toolbar from './components/Toolbar';
import Sidebar from './components/Sidebar';
import PropertyPanel from './components/PropertyPanel';
import StatusBar from './components/StatusBar';
import FloatingExecutionControl from './components/FloatingExecutionControl';
import useWebSocket from './hooks/useWebSocket';
import { useRPAStore } from './store/rpaStore';
import './App.css';

const { Header, Sider, Content } = Layout;

function App() {
  const { isRecording, flowName } = useRPAStore();
  
  // 初始化WebSocket连接
  useWebSocket();

  return (
    <Layout className="app-layout">
      {/* 顶部工具栏 */}
      <Header className="app-header">
        <div className="header-left">
          <div className="logo">
            <span className="logo-icon">🤖</span>
            <span className="logo-text">RPA Studio</span>
          </div>
          <div className="header-divider" />
          <div className="flow-info">
            <span className="flow-name">{flowName}</span>
            {isRecording && (
              <span className="recording-badge">
                <span className="recording-dot" />
                录制中
              </span>
            )}
          </div>
        </div>
        <Toolbar />
      </Header>
      
      {/* 主体区域 */}
      <Layout className="app-body">
        {/* 左侧指令面板 */}
        <Sider width={260} className="app-sidebar">
          <Sidebar />
        </Sider>
        
        {/* 中间流程编辑区 */}
        <Content className="app-content">
          <FlowEditor />
        </Content>
        
        {/* 右侧面板 */}
        <Sider width={300} className="app-properties">
          <PropertyPanel />
        </Sider>
      </Layout>
      
      {/* 底部状态栏 */}
      <StatusBar />
      
      {/* 浮动执行控制窗 */}
      <FloatingExecutionControl />
    </Layout>
  );
}

export default App;
