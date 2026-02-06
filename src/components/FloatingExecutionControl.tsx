import React, { useState, useEffect, useCallback } from 'react';
import {
  CaretRightOutlined,
  PauseOutlined,
  StopOutlined,
  UnorderedListOutlined,
  DatabaseOutlined,
  CloseOutlined,
  ArrowRightOutlined,
} from '@ant-design/icons';
import { Button, Tooltip, Badge, message } from 'antd';
import { useRPAStore, FlowStep } from '../store/rpaStore';

// 格式化执行时间为 mm:ss 格式
const formatTime = (ms: number): string => {
  const totalSeconds = Math.floor(ms / 1000);
  const minutes = Math.floor(totalSeconds / 60);
  const seconds = totalSeconds % 60;
  return `${minutes.toString().padStart(2, '0')}:${seconds.toString().padStart(2, '0')}`;
};

// 递归查找步骤
const findStepById = (steps: FlowStep[], id: string | null): FlowStep | null => {
  if (!id) return null;
  for (const step of steps) {
    if (step.id === id) return step;
    if (step.children) {
      const found = findStepById(step.children, id);
      if (found) return found;
    }
  }
  return null;
};

// 获取步骤序号
const getStepIndex = (steps: FlowStep[], id: string | null): number => {
  if (!id) return 0;
  for (let i = 0; i < steps.length; i++) {
    if (steps[i].id === id) return i + 1;
  }
  return 0;
};

export default function FloatingExecutionControl() {
  const {
    executionStatus,
    executingStepId,
    executionStartTime,
    executionElapsedTime,
    flowName,
    steps,
    startExecution,
    pauseExecution,
    resumeExecution,
    stopExecution,
    exportFlow,
  } = useRPAStore();

  const [elapsedTime, setElapsedTime] = useState(0);
  const [isExpanded, setIsExpanded] = useState(true);
  const [showLogs, setShowLogs] = useState(false);
  const [showVariables, setShowVariables] = useState(false);

  // WebSocket消息发送（通过全局方式）
  const sendMessage = useCallback((type: string, payload?: any) => {
    const ws = (window as any).rpaWebSocket;
    if (ws?.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify({ type, payload }));
      return true;
    } else {
      message.error('未连接到执行引擎，请先启动Python服务');
      return false;
    }
  }, []);

  // 转换步骤为可执行格式
  const convertStepsToExecutable = useCallback((steps: FlowStep[]) => {
    return steps.map(step => ({
      id: step.id,
      type: step.type,
      label: step.label,
      params: step.params || {},
      children: step.children ? convertStepsToExecutable(step.children) : undefined,
    }));
  }, []);

  // 更新计时器
  useEffect(() => {
    let interval: NodeJS.Timeout;
    
    if (executionStatus === 'running' && executionStartTime) {
      interval = setInterval(() => {
        const elapsed = executionElapsedTime + (Date.now() - executionStartTime);
        setElapsedTime(elapsed);
      }, 1000);
    } else if (executionStatus === 'paused') {
      setElapsedTime(executionElapsedTime);
    } else if (executionStatus === 'idle') {
      setElapsedTime(0);
    }

    return () => {
      if (interval) clearInterval(interval);
    };
  }, [executionStatus, executionStartTime, executionElapsedTime]);

  // 处理播放/暂停
  const handlePlayPause = useCallback(() => {
    if (executionStatus === 'running') {
      // 发送暂停命令到后端
      sendMessage('pause_flow');
      pauseExecution();
    } else if (executionStatus === 'paused') {
      // 发送恢复命令到后端
      sendMessage('resume_flow');
      resumeExecution();
    } else {
      // 开始执行流程
      const flow = exportFlow();
      const executableFlow = {
        ...flow,
        steps: convertStepsToExecutable(steps),
      };
      
      if (sendMessage('execute_flow', { flow: executableFlow, flowId: flow.id })) {
        startExecution();
        message.success('开始执行流程');
      }
    }
  }, [executionStatus, pauseExecution, resumeExecution, startExecution, sendMessage, exportFlow, steps, convertStepsToExecutable]);

  // 处理停止
  const handleStop = useCallback(() => {
    sendMessage('stop_flow');
    stopExecution();
    setShowLogs(false);
    setShowVariables(false);
  }, [stopExecution, sendMessage]);

  // 获取当前执行步骤信息
  const currentStep = findStepById(steps, executingStepId);
  const stepNumber = getStepIndex(steps, executingStepId);
  const totalSteps = steps.length;

  // 只在执行状态时显示（running, paused, completed, error）
  if (executionStatus === 'idle') {
    return null;
  }

  // 如果收起状态，显示迷你版本
  if (!isExpanded) {
    return (
      <div className="floating-control-mini">
        <div className="mini-content" onClick={() => setIsExpanded(true)}>
          <Badge
            status={executionStatus === 'running' ? 'processing' : executionStatus === 'paused' ? 'warning' : 'default'}
            text={executionStatus === 'running' ? '执行中' : executionStatus === 'paused' ? '已暂停' : '已完成'}
          />
          <span className="mini-time">{formatTime(elapsedTime)}</span>
        </div>
        
        <style>{`
          .floating-control-mini {
            position: fixed;
            bottom: 60px;
            right: 20px;
            background: #fff;
            border-radius: 8px;
            box-shadow: 0 4px 20px rgba(0,0,0,0.15);
            padding: 12px 16px;
            z-index: 1000;
            cursor: pointer;
            transition: all 0.3s;
          }
          
          .floating-control-mini:hover {
            box-shadow: 0 6px 24px rgba(0,0,0,0.2);
            transform: translateY(-2px);
          }
          
          .mini-content {
            display: flex;
            align-items: center;
            gap: 12px;
          }
          
          .mini-time {
            font-family: 'Roboto Mono', monospace;
            font-size: 14px;
            font-weight: 500;
            color: #262626;
          }
        `}</style>
      </div>
    );
  }

  return (
    <>
      <div className="floating-control">
        {/* 头部 */}
        <div className="control-header">
          <div className="header-left">
            <div className={`status-icon status-${executionStatus}`}>
              {stepNumber}
            </div>
            <div className="header-info">
              <div className="flow-name">{flowName}</div>
              <div className="step-info">
                {currentStep ? (
                  <>
                    执行第 <span className="step-number">{stepNumber}</span> 条指令
                    <ArrowRightOutlined className="step-arrow" />
                    <span className="step-label">[{currentStep.label}]</span>
                  </>
                ) : (
                  '准备执行...'
                )}
              </div>
            </div>
          </div>
          <div className="header-actions">
            <Button
              type="text"
              size="small"
              icon={<CloseOutlined />}
              onClick={() => setIsExpanded(false)}
            />
          </div>
        </div>

        {/* 进度条 */}
        <div className="progress-section">
          <div className="progress-bar">
            <div 
              className="progress-fill"
              style={{ width: `${(stepNumber / totalSteps) * 100}%` }}
            />
          </div>
        </div>

        {/* 底部控制区 */}
        <div className="control-footer">
          <div className="timer">
            <span className="timer-icon">⏱</span>
            <span className="timer-value">{formatTime(elapsedTime)}</span>
          </div>
          
          <div className="control-buttons">
            <Tooltip title={executionStatus === 'running' ? '暂停' : '继续'}>
              <Button
                type="primary"
                shape="circle"
                icon={executionStatus === 'running' ? <PauseOutlined /> : <CaretRightOutlined />}
                onClick={handlePlayPause}
                className={`control-btn btn-${executionStatus === 'running' ? 'pause' : 'play'}`}
              />
            </Tooltip>
            
            <Tooltip title="停止">
              <Button
                type="primary"
                shape="circle"
                danger
                icon={<StopOutlined />}
                onClick={handleStop}
                className="control-btn btn-stop"
              />
            </Tooltip>
            
            <Tooltip title="查看日志">
              <Button
                type={showLogs ? 'primary' : 'default'}
                shape="circle"
                icon={<UnorderedListOutlined />}
                onClick={() => setShowLogs(!showLogs)}
                className="control-btn"
              />
            </Tooltip>
            
            <Tooltip title="查看变量">
              <Button
                type={showVariables ? 'primary' : 'default'}
                shape="circle"
                icon={<DatabaseOutlined />}
                onClick={() => setShowVariables(!showVariables)}
                className="control-btn"
              />
            </Tooltip>
          </div>
        </div>
      </div>

      <style>{`
        .floating-control {
          position: fixed;
          bottom: 60px;
          right: 20px;
          width: 420px;
          background: #fff;
          border-radius: 12px;
          box-shadow: 0 8px 32px rgba(0,0,0,0.15);
          z-index: 1000;
          overflow: hidden;
          animation: slideIn 0.3s ease-out;
        }
        
        @keyframes slideIn {
          from {
            opacity: 0;
            transform: translateY(20px);
          }
          to {
            opacity: 1;
            transform: translateY(0);
          }
        }
        
        /* 头部样式 */
        .control-header {
          display: flex;
          align-items: flex-start;
          justify-content: space-between;
          padding: 16px 16px 12px;
          background: linear-gradient(135deg, #1890ff 0%, #096dd9 100%);
          color: #fff;
        }
        
        .header-left {
          display: flex;
          align-items: flex-start;
          gap: 12px;
          flex: 1;
          min-width: 0;
        }
        
        .status-icon {
          width: 32px;
          height: 32px;
          border-radius: 6px;
          background: rgba(255,255,255,0.2);
          display: flex;
          align-items: center;
          justify-content: center;
          font-weight: 600;
          font-size: 14px;
          flex-shrink: 0;
        }
        
        .status-icon.status-running {
          background: #52c41a;
          animation: pulse 1.5s infinite;
        }
        
        .status-icon.status-paused {
          background: #faad14;
        }
        
        .status-icon.status-error {
          background: #f5222d;
        }
        
        .status-icon.status-completed {
          background: #52c41a;
        }
        
        @keyframes pulse {
          0%, 100% { opacity: 1; }
          50% { opacity: 0.6; }
        }
        
        .header-info {
          flex: 1;
          min-width: 0;
        }
        
        .flow-name {
          font-size: 15px;
          font-weight: 600;
          margin-bottom: 4px;
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
        }
        
        .step-info {
          font-size: 13px;
          opacity: 0.9;
          display: flex;
          align-items: center;
          gap: 6px;
          flex-wrap: wrap;
        }
        
        .step-number {
          font-weight: 600;
          color: #fff;
        }
        
        .step-arrow {
          font-size: 10px;
          opacity: 0.7;
        }
        
        .step-label {
          color: #fff;
          opacity: 0.95;
          max-width: 200px;
          overflow: hidden;
          text-overflow: ellipsis;
          white-space: nowrap;
        }
        
        .header-actions .ant-btn {
          color: #fff;
          opacity: 0.8;
        }
        
        .header-actions .ant-btn:hover {
          opacity: 1;
          background: rgba(255,255,255,0.2);
        }
        
        /* 进度条 */
        .progress-section {
          padding: 8px 16px;
          background: #f0f2f5;
        }
        
        .progress-bar {
          height: 4px;
          background: #d9d9d9;
          border-radius: 2px;
          overflow: hidden;
        }
        
        .progress-fill {
          height: 100%;
          background: linear-gradient(90deg, #52c41a 0%, #73d13d 100%);
          border-radius: 2px;
          transition: width 0.5s ease;
        }
        
        /* 底部控制区 */
        .control-footer {
          display: flex;
          align-items: center;
          justify-content: space-between;
          padding: 12px 16px;
          background: #fff;
        }
        
        .timer {
          display: flex;
          align-items: center;
          gap: 8px;
          color: #595959;
          font-size: 14px;
        }
        
        .timer-icon {
          font-size: 16px;
        }
        
        .timer-value {
          font-family: 'Roboto Mono', 'SF Mono', Monaco, monospace;
          font-weight: 500;
          font-size: 16px;
          color: #262626;
          letter-spacing: 0.5px;
        }
        
        .control-buttons {
          display: flex;
          align-items: center;
          gap: 10px;
        }
        
        .control-btn {
          width: 36px;
          height: 36px;
          display: flex;
          align-items: center;
          justify-content: center;
        }
        
        .control-btn.btn-play {
          background: #52c41a;
          border-color: #52c41a;
        }
        
        .control-btn.btn-play:hover {
          background: #73d13d;
          border-color: #73d13d;
        }
        
        .control-btn.btn-pause {
          background: #faad14;
          border-color: #faad14;
        }
        
        .control-btn.btn-pause:hover {
          background: #ffc53d;
          border-color: #ffc53d;
        }
        
        .control-btn.btn-stop {
          background: #f5222d;
          border-color: #f5222d;
        }
        
        .control-btn.btn-stop:hover {
          background: #ff4d4f;
          border-color: #ff4d4f;
        }
        
        /* 响应式 */
        @media (max-width: 480px) {
          .floating-control {
            right: 10px;
            left: 10px;
            width: auto;
          }
        }
      `}</style>
    </>
  );
}
