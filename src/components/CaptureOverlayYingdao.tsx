import React, { useState, useEffect, useCallback } from 'react';
import { Modal, Button, Space, Tooltip, Badge, message } from 'antd';
import {
  AimOutlined,
  CloseOutlined,
  InfoCircleOutlined,
  CheckCircleOutlined,
  ScanOutlined,
} from '@ant-design/icons';

interface CaptureOverlayYingdaoProps {
  visible: boolean;
  onClose: () => void;
  onCapture: (mode: 'normal' | 'deep' | 'cv') => void;
  capturing?: boolean;
}

/**
 * 影刀风格元素捕获遮罩
 * 
 * 功能特点：
 * 1. 半透明黑色背景遮罩
 * 2. 显示捕获提示信息
 * 3. 显示快捷键说明
 * 4. 支持多种捕获模式切换
 * 5. 捕获倒计时显示
 */
export default function CaptureOverlayYingdao({
  visible,
  onClose,
  onCapture,
  capturing = false,
}: CaptureOverlayYingdaoProps) {
  const [mode, setMode] = useState<'normal' | 'deep' | 'cv'>('normal');
  const [countdown, setCountdown] = useState(60);
  const [hoverInfo, setHoverInfo] = useState<{
    x: number;
    y: number;
    elementName?: string;
    controlType?: string;
  } | null>(null);

  // 倒计时
  useEffect(() => {
    if (!visible) {
      setCountdown(60);
      return;
    }

    const timer = setInterval(() => {
      setCountdown((prev) => {
        if (prev <= 1) {
          onClose();
          return 0;
        }
        return prev - 1;
      });
    }, 1000);

    return () => clearInterval(timer);
  }, [visible, onClose]);

  // 监听鼠标移动（模拟）
  useEffect(() => {
    if (!visible) return;

    const handleMouseMove = (e: MouseEvent) => {
      setHoverInfo({
        x: e.clientX,
        y: e.clientY,
      });
    };

    window.addEventListener('mousemove', handleMouseMove);
    return () => window.removeEventListener('mousemove', handleMouseMove);
  }, [visible]);

  // 监听键盘事件
  useEffect(() => {
    if (!visible) return;

    const handleKeyDown = (e: KeyboardEvent) => {
      // ESC 退出
      if (e.key === 'Escape') {
        onClose();
      }
      // F2 切换模式
      if (e.key === 'F2') {
        setMode((prev) => {
          if (prev === 'normal') return 'deep';
          if (prev === 'deep') return 'cv';
          return 'normal';
        });
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [visible, onClose]);

  if (!visible) return null;

  return (
    <div
      style={{
        position: 'fixed',
        top: 0,
        left: 0,
        right: 0,
        bottom: 0,
        backgroundColor: 'rgba(0, 0, 0, 0.7)',
        zIndex: 10000,
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        pointerEvents: 'none', // 让鼠标事件穿透到下层
      }}
    >
      {/* 顶部提示栏 */}
      <div
        style={{
          position: 'absolute',
          top: 20,
          left: '50%',
          transform: 'translateX(-50%)',
          background: 'rgba(255, 255, 255, 0.95)',
          padding: '16px 32px',
          borderRadius: 8,
          boxShadow: '0 4px 20px rgba(0,0,0,0.3)',
          textAlign: 'center',
          pointerEvents: 'auto',
        }}
      >
        <div style={{ fontSize: 18, fontWeight: 600, marginBottom: 8 }}>
          <ScanOutlined style={{ marginRight: 8, color: '#722ed1' }} />
          元素捕获模式
        </div>
        <div style={{ fontSize: 14, color: '#666', marginBottom: 12 }}>
          {mode === 'normal' && '标准模式：移动鼠标到目标元素，按住 Ctrl + 左键点击捕获'}
          {mode === 'deep' && '深度模式：适用于复杂控件，按住 Ctrl + Shift + 左键点击捕获'}
          {mode === 'cv' && '图像模式：基于图像识别，点击要捕获的区域'}
        </div>
        
        {/* 模式切换 */}
        <Space>
          <Button
            type={mode === 'normal' ? 'primary' : 'default'}
            size="small"
            onClick={() => setMode('normal')}
          >
            标准
          </Button>
          <Button
            type={mode === 'deep' ? 'primary' : 'default'}
            size="small"
            onClick={() => setMode('deep')}
          >
            深度
          </Button>
          <Button
            type={mode === 'cv' ? 'primary' : 'default'}
            size="small"
            onClick={() => setMode('cv')}
          >
            图像
          </Button>
        </Space>

        <div style={{ marginTop: 12, color: '#999', fontSize: 12 }}>
          <Badge count={countdown} style={{ backgroundColor: '#ff4d4f' }} /> 秒后自动退出
          <span style={{ marginLeft: 16 }}>按 ESC 退出</span>
        </div>
      </div>

      {/* 快捷键提示 - 左下角 */}
      <div
        style={{
          position: 'absolute',
          bottom: 20,
          left: 20,
          background: 'rgba(0, 0, 0, 0.8)',
          padding: '12px 20px',
          borderRadius: 8,
          color: '#fff',
          fontSize: 13,
          pointerEvents: 'auto',
        }}
      >
        <div style={{ fontWeight: 600, marginBottom: 8 }}>快捷键</div>
        <div>Ctrl + 左键 = 捕获元素</div>
        <div>Ctrl + Shift + 左键 = 捕获悬停元素</div>
        <div>ESC = 退出捕获</div>
        <div>F2 = 切换模式</div>
      </div>

      {/* 当前位置提示 - 跟随鼠标 */}
      {hoverInfo && (
        <div
          style={{
            position: 'fixed',
            left: hoverInfo.x + 20,
            top: hoverInfo.y + 20,
            background: 'rgba(114, 46, 209, 0.95)',
            color: '#fff',
            padding: '8px 12px',
            borderRadius: 4,
            fontSize: 12,
            pointerEvents: 'none',
            zIndex: 10001,
            boxShadow: '0 2px 8px rgba(0,0,0,0.3)',
          }}
        >
          <div style={{ fontWeight: 600 }}>准备捕获</div>
          <div>位置: {hoverInfo.x}, {hoverInfo.y}</div>
        </div>
      )}

      {/* 关闭按钮 */}
      <Button
        type="text"
        style={{
          position: 'absolute',
          top: 20,
          right: 20,
          color: '#fff',
          fontSize: 20,
          pointerEvents: 'auto',
        }}
        onClick={onClose}
        icon={<CloseOutlined />}
      />
    </div>
  );
}
