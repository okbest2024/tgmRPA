import React from 'react';
import { Badge, Tooltip } from 'antd';
import {
  ApiOutlined,
  PlayCircleOutlined,
  VideoCameraOutlined,
  NodeIndexOutlined,
  LinkOutlined,
} from '@ant-design/icons';
import { useRPAStore } from '../store/rpaStore';

export default function StatusBar() {
  const { 
    wsConnected, 
    executionStatus, 
    isRecording, 
    steps 
  } = useRPAStore();

  // 执行状态文本
  const getExecutionStatusText = () => {
    switch (executionStatus) {
      case 'running':
        return '运行中';
      case 'paused':
        return '已暂停';
      case 'completed':
        return '已完成';
      case 'error':
        return '执行出错';
      default:
        return '就绪';
    }
  };

  // 执行状态颜色
  const getExecutionStatusColor = () => {
    switch (executionStatus) {
      case 'running':
        return '#1677ff';
      case 'paused':
        return '#faad14';
      case 'completed':
        return '#52c41a';
      case 'error':
        return '#f5222d';
      default:
        return '#8c8c8c';
    }
  };

  return (
    <div className="app-status-bar">
      <div className="status-left">
        <Tooltip title={wsConnected ? '引擎已连接' : '引擎未连接'}>
          <div className="status-item">
            <ApiOutlined 
              style={{ 
                color: wsConnected ? '#52c41a' : '#f5222d',
                fontSize: 14 
              }} 
            />
            <span>{wsConnected ? '已连接' : '未连接'}</span>
          </div>
        </Tooltip>

        <div className="status-item">
          <PlayCircleOutlined 
            style={{ 
              color: getExecutionStatusColor(),
              fontSize: 14 
            }} 
          />
          <span style={{ color: getExecutionStatusColor() }}>
            {getExecutionStatusText()}
          </span>
        </div>

        {isRecording && (
          <div className="status-item">
            <VideoCameraOutlined style={{ color: '#f5222d', fontSize: 14 }} />
            <span style={{ color: '#f5222d' }}>录制中</span>
          </div>
        )}
      </div>

      <div className="status-right">
        <Tooltip title="流程步骤数">
          <div className="status-item">
            <NodeIndexOutlined style={{ fontSize: 14 }} />
            <span>{steps.length} 步骤</span>
          </div>
        </Tooltip>

        <Tooltip title="WebSocket连接">
          <div className="status-item">
            <LinkOutlined 
              style={{ 
                color: wsConnected ? '#52c41a' : '#8c8c8c',
                fontSize: 14 
              }} 
            />
            <span>ws://127.0.0.1:8765</span>
          </div>
        </Tooltip>
      </div>
    </div>
  );
}
