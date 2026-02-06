import { useState } from 'react';
import {
  PlayCircleOutlined,
  PauseCircleOutlined,
  StopOutlined,
  VideoCameraOutlined,
  VideoCameraAddOutlined,
  SaveOutlined,
  FolderOpenOutlined,
  FileAddOutlined,
  BugOutlined,
  SettingOutlined,
  QuestionCircleOutlined,
} from '@ant-design/icons';
import { Button, Space, Tooltip, Modal, message, Dropdown } from 'antd';
import { useRPAStore } from '../store/rpaStore';

export default function Toolbar() {
  const {
    executionStatus,
    isRecording,
    exportFlow,
    setRecording,
    createNewFlow,
    flowName,
    steps,
    startExecution,
    stopExecution,
    elementLibrary,
  } = useRPAStore();

  const [isDebugModalVisible, setIsDebugModalVisible] = useState(false);

  // WebSocket消息发送（通过全局方式）
  const sendMessage = (type: string, payload?: any) => {
    const ws = (window as any).rpaWebSocket;
    if (ws?.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify({ type, payload }));
      return true;
    } else {
      message.error('未连接到执行引擎，请先启动Python服务');
      return false;
    }
  };

  // 执行流程
  const handleExecute = () => {
    // 转换步骤为后端可执行的格式
    const flow = exportFlow();
    const executableFlow = {
      ...flow,
      steps: convertStepsToExecutable(steps),
    };
    
    // 打印调试信息
    console.log('执行流程 - steps:', steps);
    console.log('执行流程 - executableFlow:', executableFlow);
    console.log('执行流程 - elementLibrary:', elementLibrary);
    
    if (sendMessage('execute_flow', { 
      flow: executableFlow, 
      flowId: flow.id,
      elementLibrary: elementLibrary,
    })) {
      startExecution();
      message.success('开始执行流程');
    }
  };

  // 转换步骤为可执行格式
  const convertStepsToExecutable = (steps: any[]) => {
    return steps.map(step => ({
      id: step.id,
      type: step.type,
      label: step.label,
      params: step.params || {},
      children: step.children ? convertStepsToExecutable(step.children) : undefined,
    }));
  };

  // 停止流程
  const handleStop = () => {
    sendMessage('stop_flow');
    stopExecution();
    message.info('流程已停止');
  };

  // 暂停/恢复流程
  const handlePauseResume = () => {
    if (executionStatus === 'running') {
      sendMessage('pause_flow');
    } else if (executionStatus === 'paused') {
      sendMessage('resume_flow');
    }
  };

  // 开始录制
  const handleStartRecording = () => {
    if (sendMessage('start_recording')) {
      setRecording(true);
      message.success('开始录制操作');
    }
  };

  // 停止录制
  const handleStopRecording = () => {
    sendMessage('stop_recording');
    setRecording(false);
    message.success('停止录制');
  };

  // 保存流程
  const handleSave = () => {
    const flow = exportFlow();
    const blob = new Blob([JSON.stringify(flow, null, 2)], {
      type: 'application/json',
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${flow.name || 'flow'}.json`;
    a.click();
    URL.revokeObjectURL(url);
    message.success('流程已保存');
  };

  // 打开流程
  const handleOpen = () => {
    const input = document.createElement('input');
    input.type = 'file';
    input.accept = '.json';
    input.onchange = (e: any) => {
      const file = e.target.files[0];
      if (file) {
        const reader = new FileReader();
        reader.onload = (event) => {
          try {
            const flow = JSON.parse(event.target?.result as string);
            useRPAStore.getState().loadFlow(flow);
            message.success('流程已加载');
          } catch (err) {
            message.error('无效的流程文件');
          }
        };
        reader.readAsText(file);
      }
    };
    input.click();
  };

  // 新建流程
  const handleNew = () => {
    Modal.confirm({
      title: '新建流程',
      content: '当前流程未保存，确定要新建吗？',
      onOk: () => {
        createNewFlow();
        message.success('已创建新流程');
      },
    });
  };

  // 调试运行（单步）
  const handleDebug = () => {
    setIsDebugModalVisible(true);
  };

  // 更多菜单
  const moreMenuItems = [
    { key: 'settings', label: '设置', icon: <SettingOutlined /> },
    { key: 'help', label: '帮助', icon: <QuestionCircleOutlined /> },
  ];

  return (
    <div className="toolbar">
      <Space>
        {/* 文件操作 */}
        <Tooltip title="新建">
          <Button icon={<FileAddOutlined />} onClick={handleNew} />
        </Tooltip>
        <Tooltip title="打开">
          <Button icon={<FolderOpenOutlined />} onClick={handleOpen} />
        </Tooltip>
        <Tooltip title="保存">
          <Button icon={<SaveOutlined />} onClick={handleSave} />
        </Tooltip>

        <div className="toolbar-divider" />

        {/* 执行控制 */}
        {executionStatus === 'running' ? (
          <Tooltip title="暂停">
            <Button
              icon={<PauseCircleOutlined />}
              onClick={handlePauseResume}
            />
          </Tooltip>
        ) : executionStatus === 'paused' ? (
          <Tooltip title="恢复">
            <Button
              type="primary"
              icon={<PlayCircleOutlined />}
              onClick={handlePauseResume}
            />
          </Tooltip>
        ) : (
          <Tooltip title="执行">
            <Button
              type="primary"
              icon={<PlayCircleOutlined />}
              onClick={handleExecute}
            >
              运行
            </Button>
          </Tooltip>
        )}

        <Tooltip title="停止">
          <Button
            danger
            icon={<StopOutlined />}
            onClick={handleStop}
            disabled={executionStatus === 'idle'}
          />
        </Tooltip>

        <Tooltip title="调试">
          <Button icon={<BugOutlined />} onClick={handleDebug}>
            调试
          </Button>
        </Tooltip>

        <div className="toolbar-divider" />

        {/* 录制 */}
        {isRecording ? (
          <Tooltip title="停止录制">
            <Button
              danger
              icon={<VideoCameraAddOutlined />}
              onClick={handleStopRecording}
            >
              录制中
            </Button>
          </Tooltip>
        ) : (
          <Tooltip title="录制">
            <Button
              icon={<VideoCameraOutlined />}
              onClick={handleStartRecording}
            >
              录制
            </Button>
          </Tooltip>
        )}
      </Space>

      <Modal
        title="调试模式"
        open={isDebugModalVisible}
        onCancel={() => setIsDebugModalVisible(false)}
        footer={null}
      >
        <p>调试功能开发中...</p>
      </Modal>

      <style>{`
        .toolbar {
          display: flex;
          align-items: center;
        }
        .toolbar-divider {
          width: 1px;
          height: 24px;
          background: #e8e8e8;
          margin: 0 4px;
        }
      `}</style>
    </div>
  );
}
