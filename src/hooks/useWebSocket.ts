import { useEffect, useRef, useCallback } from 'react';
import { useRPAStore } from '../store/rpaStore';

const WS_URL = 'ws://127.0.0.1:8765';
const RECONNECT_DELAY = 3000;
const HEARTBEAT_INTERVAL = 30000;

export function useWebSocket() {
  const ws = useRef<WebSocket | null>(null);
  const reconnectTimer = useRef<ReturnType<typeof setTimeout>>();
  const heartbeatTimer = useRef<ReturnType<typeof setInterval>>();
  const isConnecting = useRef(false);
  const reconnectAttempts = useRef(0);
  const MAX_RECONNECT_ATTEMPTS = 10;

  const {
    setWsConnected,
    setExecutionStatus,
    setExecutingStepId,
    addLog,
    setVariables,
    stopExecution,
    pauseExecution,
    resumeExecution,
  } = useRPAStore();

  const clearHeartbeat = useCallback(() => {
    if (heartbeatTimer.current) {
      clearInterval(heartbeatTimer.current);
      heartbeatTimer.current = undefined;
    }
  }, []);

  const startHeartbeat = useCallback(() => {
    clearHeartbeat();
    heartbeatTimer.current = setInterval(() => {
      if (ws.current?.readyState === WebSocket.OPEN) {
        ws.current.send(JSON.stringify({ type: 'ping' }));
      }
    }, HEARTBEAT_INTERVAL);
  }, [clearHeartbeat]);

  const connect = useCallback(() => {
    // 防止重复连接
    if (isConnecting.current) {
      console.log('[WebSocket] 连接正在进行中，跳过');
      return;
    }

    // 如果已经连接，不重复连接
    if (ws.current?.readyState === WebSocket.OPEN) {
      console.log('[WebSocket] 已经连接，跳过');
      return;
    }

    // 检查重连次数
    if (reconnectAttempts.current >= MAX_RECONNECT_ATTEMPTS) {
      console.error('[WebSocket] 重连次数过多，停止重连');
      addLog({
        id: Date.now().toString(),
        timestamp: Date.now(),
        level: 'error',
        message: 'WebSocket 重连失败次数过多，请刷新页面或检查后端服务',
      });
      return;
    }

    isConnecting.current = true;
    reconnectAttempts.current++;

    try {
      console.log(`[WebSocket] 尝试连接... (第 ${reconnectAttempts.current} 次)`);

      // 清理旧连接
      if (ws.current) {
        try {
          ws.current.onclose = null;
          ws.current.onerror = null;
          ws.current.onmessage = null;
          ws.current.onopen = null;
          if (ws.current.readyState === WebSocket.OPEN || ws.current.readyState === WebSocket.CONNECTING) {
            ws.current.close();
          }
        } catch (e) {
          console.error('[WebSocket] 清理旧连接失败:', e);
        }
      }

      ws.current = new WebSocket(WS_URL);

      ws.current.onopen = () => {
        console.log('[WebSocket] 连接成功');
        isConnecting.current = false;
        reconnectAttempts.current = 0;
        setWsConnected(true);
        startHeartbeat();

        // 将 WebSocket 实例暴露到全局
        (window as any).rpaWebSocket = ws.current;
      };

      ws.current.onclose = (event) => {
        console.log(`[WebSocket] 连接关闭: code=${event.code}, reason=${event.reason}`);
        isConnecting.current = false;
        setWsConnected(false);
        clearHeartbeat();

        // 清理全局引用
        if ((window as any).rpaWebSocket === ws.current) {
          (window as any).rpaWebSocket = null;
        }

        // 延迟重连
        if (reconnectTimer.current) {
          clearTimeout(reconnectTimer.current);
        }
        reconnectTimer.current = setTimeout(() => {
          connect();
        }, RECONNECT_DELAY);
      };

      ws.current.onerror = (error) => {
        console.error('[WebSocket] 连接错误:', error);
        isConnecting.current = false;
      };

      ws.current.onmessage = (event) => {
        try {
          const message = JSON.parse(event.data);

          // 处理心跳响应
          if (message.type === 'pong') {
            return;
          }

          handleMessage(message);
        } catch (e) {
          console.error('[WebSocket] 解析消息失败:', e);
        }
      };
    } catch (e) {
      console.error('[WebSocket] 连接失败:', e);
      isConnecting.current = false;

      // 延迟重连
      if (reconnectTimer.current) {
        clearTimeout(reconnectTimer.current);
      }
      reconnectTimer.current = setTimeout(() => {
        connect();
      }, RECONNECT_DELAY);
    }
  }, [setWsConnected, startHeartbeat, clearHeartbeat, addLog]);

  const handleMessage = useCallback((message: any) => {
    const { type, payload } = message;

    switch (type) {
      case 'connected':
        addLog({
          id: Date.now().toString(),
          timestamp: Date.now(),
          level: 'info',
          message: payload.message || '已连接到执行引擎',
        });
        break;

      case 'node_start':
        setExecutingStepId(payload.nodeId);
        addLog({
          id: Date.now().toString(),
          timestamp: Date.now(),
          level: 'info',
          message: `开始执行: ${payload.nodeId}`,
        });
        break;

      case 'node_complete':
        addLog({
          id: Date.now().toString(),
          timestamp: Date.now(),
          level: 'success',
          message: `执行完成: ${payload.nodeId}`,
        });
        break;

      case 'flow_complete':
        stopExecution();
        addLog({
          id: Date.now().toString(),
          timestamp: Date.now(),
          level: 'success',
          message: `流程执行完成，耗时: ${payload.duration?.toFixed(2)}秒`,
        });
        break;

      case 'flow_error':
        stopExecution();
        addLog({
          id: Date.now().toString(),
          timestamp: Date.now(),
          level: 'error',
          message: `流程执行错误: ${payload.error}`,
        });
        break;

      case 'flow_paused':
        pauseExecution();
        addLog({
          id: Date.now().toString(),
          timestamp: Date.now(),
          level: 'info',
          message: '流程已暂停',
        });
        break;

      case 'flow_resumed':
        resumeExecution();
        addLog({
          id: Date.now().toString(),
          timestamp: Date.now(),
          level: 'info',
          message: '流程已恢复',
        });
        break;

      case 'log':
        addLog({
          id: Date.now().toString(),
          timestamp: payload.timestamp || Date.now(),
          level: payload.level?.toLowerCase() || 'info',
          message: payload.message,
        });
        break;

      case 'recording_stopped':
        addLog({
          id: Date.now().toString(),
          timestamp: Date.now(),
          level: 'info',
          message: `录制完成，共 ${payload.actions?.length || 0} 个操作`,
        });
        break;

      default:
        console.log('[WebSocket] 未知消息类型:', type, payload);
    }
  }, [setWsConnected, setExecutingStepId, addLog, setVariables, stopExecution, pauseExecution, resumeExecution]);

  useEffect(() => {
    connect();

    return () => {
      clearHeartbeat();
      if (reconnectTimer.current) {
        clearTimeout(reconnectTimer.current);
      }
      if (ws.current) {
        try {
          ws.current.close();
        } catch (e) {
          console.error('[WebSocket] 关闭连接失败:', e);
        }
      }
    };
  }, [connect, clearHeartbeat]);

  // 发送消息的辅助函数
  const sendMessage = useCallback((type: string, payload?: any) => {
    if (ws.current?.readyState === WebSocket.OPEN) {
      ws.current.send(JSON.stringify({ type, payload }));
      return true;
    } else {
      console.warn('[WebSocket] 未连接，无法发送消息');
      return false;
    }
  }, []);

  return { sendMessage };
}

export default useWebSocket;
