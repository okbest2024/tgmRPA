import React, { useState, useCallback } from 'react';
import {
  PlusOutlined,
  DeleteOutlined,
  EditOutlined,
  PlayCircleOutlined,
  CheckCircleOutlined,
  GlobalOutlined,
  DesktopOutlined,
  KeyOutlined,
  DatabaseOutlined,
  FileExcelOutlined,
  CodeOutlined,
  EyeOutlined,
  SyncOutlined,
  ClockCircleOutlined,
  CopyOutlined,
  DragOutlined,
  CaretRightOutlined,
  CaretDownOutlined,
  HolderOutlined,
} from '@ant-design/icons';
import { Button, Dropdown, Empty, Tooltip, Badge, message, Menu } from 'antd';
import { useRPAStore, FlowStep } from '../store/rpaStore';
import NodeConfigModal from './NodeConfigModal';

// Dnd Kit 拖拽库
import {
  DndContext,
  closestCenter,
  KeyboardSensor,
  PointerSensor,
  useSensor,
  useSensors,
  DragEndEvent,
  DragOverlay,
  DragStartEvent,
} from '@dnd-kit/core';
import {
  arrayMove,
  SortableContext,
  sortableKeyboardCoordinates,
  useSortable,
  verticalListSortingStrategy,
} from '@dnd-kit/sortable';
import { CSS } from '@dnd-kit/utilities';

// 指令图标映射
const iconMap: Record<string, React.ReactNode> = {
  'web.open': <GlobalOutlined />,
  'web.click': <GlobalOutlined />,
  'web.type': <GlobalOutlined />,
  'web.getText': <GlobalOutlined />,
  'web.close': <GlobalOutlined />,
  // 桌面软件自动化
  'desktop.launch': <DesktopOutlined />,
  'desktop.close': <DesktopOutlined />,
  'desktop.attach': <DesktopOutlined />,
  'desktop.click': <DesktopOutlined />,
  'desktop.doubleClick': <DesktopOutlined />,
  'desktop.rightClick': <DesktopOutlined />,
  'desktop.hover': <DesktopOutlined />,
  'desktop.type': <DesktopOutlined />,
  'desktop.clear': <DesktopOutlined />,
  'desktop.getText': <DesktopOutlined />,
  'desktop.getAttribute': <DesktopOutlined />,
  'desktop.exists': <DesktopOutlined />,
  'desktop.wait': <DesktopOutlined />,
  'desktop.activate': <DesktopOutlined />,
  'desktop.maximize': <DesktopOutlined />,
  'desktop.minimize': <DesktopOutlined />,
  'desktop.restore': <DesktopOutlined />,
  'desktop.getWindowInfo': <DesktopOutlined />,
  'desktop.screenshot': <DesktopOutlined />,
  // 鼠标键盘
  'mouse.click': <KeyOutlined />,
  'mouse.move': <KeyOutlined />,
  'mouse.scroll': <KeyOutlined />,
  'keyboard.key': <KeyOutlined />,
  'keyboard.hotkey': <KeyOutlined />,
  // 数据处理
  'data.setVariable': <DatabaseOutlined />,
  'data.getVariable': <DatabaseOutlined />,
  'data.concat': <DatabaseOutlined />,
  'data.parseJSON': <DatabaseOutlined />,
  // Excel
  'excel.open': <FileExcelOutlined />,
  'excel.readCell': <FileExcelOutlined />,
  'excel.writeCell': <FileExcelOutlined />,
  'excel.save': <FileExcelOutlined />,
  // 控制流
  'control.wait': <ClockCircleOutlined />,
  'control.log': <CodeOutlined />,
  'control.stop': <CodeOutlined />,
  'condition': <EyeOutlined />,
  'loop': <SyncOutlined />,
  // 开始结束
  'start': <PlayCircleOutlined style={{ color: '#52c41a' }} />,
  'end': <CheckCircleOutlined style={{ color: '#f5222d' }} />,
};

// 获取指令图标
const getIcon = (step: FlowStep) => {
  if (iconMap[step.type]) return iconMap[step.type];
  if (step.icon) return <span>{step.icon}</span>;
  return <CodeOutlined />;
};

// 获取指令颜色
const getIconColor = (type: string) => {
  if (type.startsWith('web.')) return '#1677ff';
  if (type.startsWith('desktop.')) return '#722ed1';
  if (type.startsWith('mouse.') || type.startsWith('keyboard.')) return '#fa8c16';
  if (type.startsWith('data.')) return '#13c2c2';
  if (type.startsWith('excel.')) return '#52c41a';
  if (type.startsWith('control.')) return '#8c8c8c';
  if (type === 'condition') return '#faad14';
  if (type === 'loop') return '#eb2f96';
  return '#595959';
};

// 格式化参数显示
const formatParams = (step: FlowStep) => {
  const params = step.params || {};
  const entries = Object.entries(params).filter(([_, v]) => v !== undefined && v !== '' && v !== null);
  if (entries.length === 0) return '';

  const firstEntry = entries[0];
  let preview = `${firstEntry[1]}`;
  if (preview.length > 20) preview = preview.substring(0, 20) + '...';
  if (entries.length > 1) preview += ` 等${entries.length}个参数`;
  return preview;
};

// 可拖拽的步骤项组件
interface SortableStepItemProps {
  step: FlowStep;
  index: number;
  isOverlay?: boolean;
}

const SortableStepItem: React.FC<SortableStepItemProps> = ({ step, index, isOverlay }) => {
  const {
    selectedStepId,
    executingStepId,
    executionStatus,
    expandedStepIds,
    setSelectedStepId,
    openConfigModal,
    removeStep,
    toggleStepExpanded,
    toggleStepDisabled,
    setSteps,
    steps,
  } = useRPAStore();
  
  const [contextMenuVisible, setContextMenuVisible] = useState(false);

  const {
    attributes,
    listeners,
    setNodeRef,
    transform,
    transition,
    isDragging,
  } = useSortable({ 
    id: step.id,
    disabled: step.type === 'start' || step.type === 'end', // 开始和结束不能拖拽
  });

  const isSelected = selectedStepId === step.id;
  const isExecuting = executingStepId === step.id;
  const isExpanded = expandedStepIds.includes(step.id);
  const hasChildren = step.children && step.children.length > 0;

  const style: React.CSSProperties = {
    transform: CSS.Transform.toString(transform),
    transition,
    opacity: isDragging ? 0.5 : 1,
    zIndex: isOverlay ? 999 : 'auto',
  };

  const handleClick = () => {
    setSelectedStepId(step.id);
  };

  const handleDoubleClick = () => {
    openConfigModal(step.id);
  };

  const handleDelete = (e: React.MouseEvent) => {
    e.stopPropagation();
    removeStep(step.id);
  };

  const handleDuplicate = (e: React.MouseEvent) => {
    e.stopPropagation();
    const newStep: FlowStep = {
      ...step,
      id: `step_${Date.now()}`,
      label: `${step.label}_复制`,
    };
    const currentIndex = steps.findIndex(s => s.id === step.id);
    const newSteps = [...steps];
    newSteps.splice(currentIndex + 1, 0, newStep);
    setSteps(newSteps);
    message.success('指令已复制');
  };
  
  const handleToggleDisabled = () => {
    toggleStepDisabled(step.id);
    message.success(step.isDisabled ? '指令已启用' : '指令已禁用');
    setContextMenuVisible(false);
  };
  
  const handleRunFromHere = () => {
    message.info('从当前指令开始运行（功能开发中）');
    setContextMenuVisible(false);
  };

  // 右键菜单项
  const contextMenuItems = [
    {
      key: 'copy',
      label: '复制',
      icon: <CopyOutlined />,
      onClick: () => {
        handleDuplicate({ stopPropagation: () => {} } as React.MouseEvent);
        setContextMenuVisible(false);
      },
    },
    {
      key: 'delete',
      label: '删除',
      icon: <DeleteOutlined />,
      danger: true,
      disabled: step.type === 'start' || step.type === 'end',
      onClick: () => {
        removeStep(step.id);
        setContextMenuVisible(false);
      },
    },
    { type: 'divider' as const },
    {
      key: 'toggle',
      label: step.isDisabled ? '启用此指令' : '禁用此指令',
      icon: step.isDisabled ? <CheckCircleOutlined /> : <EyeOutlined />,
      disabled: step.type === 'start' || step.type === 'end',
      onClick: handleToggleDisabled,
    },
    {
      key: 'run',
      label: '从此处开始运行',
      icon: <PlayCircleOutlined />,
      onClick: handleRunFromHere,
    },
  ];
  
  const handleContextMenu = (e: React.MouseEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setContextMenuVisible(true);
  };

  return (
    <Dropdown
      menu={{ items: contextMenuItems }}
      trigger={['contextMenu']}
      open={contextMenuVisible}
      onOpenChange={setContextMenuVisible}
    >
    <div
      ref={setNodeRef}
      style={style}
      {...attributes}
      {...listeners}
      className={`flow-step-item ${isSelected ? 'selected' : ''} ${isExecuting ? 'executing' : ''} ${step.isDisabled ? 'disabled' : ''} ${isOverlay ? 'dragging-overlay' : ''}`}
      onClick={handleClick}
      onDoubleClick={handleDoubleClick}
    >
      {/* 拖拽指示器（仅视觉提示） */}
      <div className="drag-indicator">
        <HolderOutlined style={{ color: '#bfbfbf', fontSize: 16 }} />
      </div>

      {/* 序号 */}
      <div className={`step-number ${isExecuting ? 'executing' : ''}`}>
        {index + 1}
      </div>

      {/* 展开/折叠按钮（仅条件/循环） */}
      {(step.type === 'condition' || step.type === 'loop') && (
        <div
          className="expand-btn"
          onClick={(e) => { e.stopPropagation(); toggleStepExpanded(step.id); }}
        >
          {isExpanded ? <CaretDownOutlined /> : <CaretRightOutlined />}
        </div>
      )}

      {/* 步骤内容 */}
      <div className="step-content">
        <div className="step-icon" style={{ color: getIconColor(step.type) }}>
          {getIcon(step)}
        </div>
        <div className="step-info">
          <div className="step-title">
            {step.label}
            {isExecuting && <span className="executing-badge">执行中</span>}
          </div>
          <div className="step-params">{formatParams(step)}</div>
        </div>
      </div>

      {/* 操作按钮 */}
      <div className="step-actions">
        <Tooltip title="编辑">
          <Button
            type="text"
            size="small"
            icon={<EditOutlined />}
            onClick={(e) => { e.stopPropagation(); openConfigModal(step.id); }}
          />
        </Tooltip>
        <Tooltip title="复制">
          <Button
            type="text"
            size="small"
            icon={<CopyOutlined />}
            onClick={handleDuplicate}
          />
        </Tooltip>
        {step.type !== 'start' && step.type !== 'end' && (
          <Tooltip title="删除">
            <Button
              type="text"
              size="small"
              danger
              icon={<DeleteOutlined />}
              onClick={handleDelete}
            />
          </Tooltip>
        )}
      </div>

      {/* 子步骤 */}
      {hasChildren && isExpanded && (
        <div className="child-steps">
          {step.children?.map((child, childIndex) => (
            <div key={child.id} className="child-step-item">
              <div className="child-line" />
              <SortableStepItem
                step={child}
                index={childIndex}
              />
            </div>
          ))}
        </div>
      )}
    </div>
    </Dropdown>
  );
};

// 主编辑器组件
export default function FlowEditor() {
  const { steps, flowName, setFlowInfo, setSteps } = useRPAStore();
  const [isEditingName, setIsEditingName] = useState(false);
  const [tempName, setTempName] = useState(flowName);
  const [activeId, setActiveId] = useState<string | null>(null);

  // 传感器配置
  const sensors = useSensors(
    useSensor(PointerSensor, {
      activationConstraint: {
        distance: 8, // 移动8px后才触发拖拽，避免误触
      },
    }),
    useSensor(KeyboardSensor, {
      coordinateGetter: sortableKeyboardCoordinates,
    })
  );

  const handleNameSubmit = () => {
    if (tempName.trim()) {
      setFlowInfo(tempName.trim());
    }
    setIsEditingName(false);
  };

  // 拖拽开始
  const handleDragStart = (event: DragStartEvent) => {
    setActiveId(event.active.id as string);
  };

  // 拖拽结束
  const handleDragEnd = (event: DragEndEvent) => {
    const { active, over } = event;

    if (over && active.id !== over.id) {
      const oldIndex = steps.findIndex((step) => step.id === active.id);
      const newIndex = steps.findIndex((step) => step.id === over.id);

      if (oldIndex !== -1 && newIndex !== -1) {
        const newSteps = arrayMove(steps, oldIndex, newIndex);
        setSteps(newSteps);
        message.success('指令已移动');
      }
    }

    setActiveId(null);
  };

  // 在选中步骤后插入新步骤
  const handleAddStep = (type: string, label: string) => {
    const newStep: FlowStep = {
      id: `step_${Date.now()}`,
      type,
      label,
      params: {},
    };

    // 找到合适的位置插入（在开始和结束之间）
    const startIndex = steps.findIndex(s => s.type === 'start');
    const endIndex = steps.findIndex(s => s.type === 'end');
    const insertIndex = endIndex > 0 ? endIndex : steps.length;

    const newSteps = [...steps];
    newSteps.splice(insertIndex, 0, newStep);
    setSteps(newSteps);
  };

  // 添加菜单项
  const addMenuItems = [
    { key: 'web.open', label: '打开网页', icon: <GlobalOutlined /> },
    { key: 'web.click', label: '点击元素(web)', icon: <GlobalOutlined /> },
    { key: 'web.type', label: '输入文本(web)', icon: <GlobalOutlined /> },
    { type: 'divider' as const },
    { key: 'desktop.launch', label: '启动应用', icon: <DesktopOutlined /> },
    { key: 'desktop.click', label: '点击元素(桌面)', icon: <DesktopOutlined /> },
    { key: 'desktop.type', label: '输入文本(桌面)', icon: <DesktopOutlined /> },
    { type: 'divider' as const },
    { key: 'condition', label: '条件判断', icon: <EyeOutlined /> },
    { key: 'loop', label: '循环', icon: <SyncOutlined /> },
    { type: 'divider' as const },
    { key: 'data.setVariable', label: '设置变量', icon: <DatabaseOutlined /> },
    { key: 'control.wait', label: '等待', icon: <ClockCircleOutlined /> },
  ];

  const activeStep = activeId ? steps.find(s => s.id === activeId) : null;

  return (
    <div className="flow-editor">
      {/* 头部 */}
      <div className="flow-editor-header">
        <div className="flow-title">
          {isEditingName ? (
            <input
              className="flow-title-input"
              value={tempName}
              onChange={(e) => setTempName(e.target.value)}
              onBlur={handleNameSubmit}
              onKeyDown={(e) => e.key === 'Enter' && handleNameSubmit()}
              autoFocus
            />
          ) : (
            <span className="flow-title-text" onClick={() => setIsEditingName(true)}>
              {flowName}
              <EditOutlined className="edit-icon" />
            </span>
          )}
          <span className="flow-ext">.flow</span>
        </div>

        <Dropdown
          menu={{
            items: addMenuItems,
            onClick: ({ key }) => {
              const item = addMenuItems.find(i => i.key === key);
              if (item && 'label' in item) {
                handleAddStep(key, item.label as string);
              }
            }
          }}
          placement="bottomRight"
        >
          <Button type="primary" icon={<PlusOutlined />}>添加指令</Button>
        </Dropdown>
      </div>

      {/* 流程步骤列表 - 拖拽区域 */}
      <div className="flow-steps-container">
        {steps.length === 0 ? (
          <Empty
            description="暂无流程步骤，请点击上方按钮添加"
            image={Empty.PRESENTED_IMAGE_SIMPLE}
          />
        ) : (
          <DndContext
            sensors={sensors}
            collisionDetection={closestCenter}
            onDragStart={handleDragStart}
            onDragEnd={handleDragEnd}
          >
            <SortableContext
              items={steps.map(s => s.id)}
              strategy={verticalListSortingStrategy}
            >
              <div className="flow-steps-list">
                {steps.map((step, index) => (
                  <SortableStepItem
                    key={step.id}
                    step={step}
                    index={index}
                  />
                ))}
              </div>
            </SortableContext>

            {/* 拖拽时的预览 */}
            <DragOverlay>
              {activeStep ? (
                <SortableStepItem
                  step={activeStep}
                  index={steps.findIndex(s => s.id === activeStep.id)}
                  isOverlay
                />
              ) : null}
            </DragOverlay>
          </DndContext>
        )}

        {/* 添加按钮 */}
        <div className="add-step-placeholder">
          <Button
            type="dashed"
            block
            icon={<PlusOutlined />}
            onClick={() => handleAddStep('web.open', '打开网页')}
          >
            点击此处或拖拽左侧指令添加步骤
          </Button>
        </div>
      </div>

      {/* 属性配置弹窗 */}
      <NodeConfigModal />

      <style>{`
        .flow-editor {
          height: 100%;
          display: flex;
          flex-direction: column;
          background: #fafafa;
        }

        .flow-editor-header {
          display: flex;
          align-items: center;
          justify-content: space-between;
          padding: 12px 16px;
          background: #fff;
          border-bottom: 1px solid #e8e8e8;
        }

        .flow-title {
          display: flex;
          align-items: center;
          gap: 8px;
        }

        .flow-title-text {
          font-size: 16px;
          font-weight: 500;
          color: #262626;
          cursor: pointer;
          display: flex;
          align-items: center;
          gap: 8px;
        }

        .flow-title-text:hover .edit-icon {
          opacity: 1;
        }

        .edit-icon {
          font-size: 12px;
          color: #8c8c8c;
          opacity: 0;
          transition: opacity 0.2s;
        }

        .flow-title-input {
          font-size: 16px;
          font-weight: 500;
          border: 1px solid #1677ff;
          border-radius: 4px;
          padding: 4px 8px;
          outline: none;
        }

        .flow-ext {
          color: #8c8c8c;
          font-size: 14px;
        }

        .flow-steps-container {
          flex: 1;
          overflow-y: auto;
          padding: 16px;
        }

        .flow-steps-list {
          display: flex;
          flex-direction: column;
          gap: 8px;
        }

        .flow-step-item {
          display: flex;
          align-items: center;
          padding: 12px 16px;
          background: #fff;
          border: 1px solid #e8e8e8;
          border-radius: 6px;
          cursor: pointer;
          transition: all 0.2s;
          min-height: 56px;
          position: relative;
        }

        .flow-step-item:hover {
          border-color: #1677ff;
          box-shadow: 0 2px 8px rgba(0,0,0,0.08);
        }

        .flow-step-item.selected {
          border-color: #1677ff;
          background: #e6f4ff;
        }

        .flow-step-item.executing {
          border-color: #1677ff;
          background: #e6f4ff;
          animation: pulse 1.5s infinite;
        }

        .flow-step-item.disabled {
          opacity: 0.5;
        }

        .flow-step-item.dragging-overlay {
          box-shadow: 0 8px 24px rgba(0,0,0,0.15);
          border-color: #1677ff;
          background: #fff;
          transform: scale(1.02);
        }

        @keyframes pulse {
          0%, 100% { box-shadow: 0 0 0 0 rgba(22, 119, 255, 0.4); }
          50% { box-shadow: 0 0 0 4px rgba(22, 119, 255, 0.1); }
        }

        .flow-step-item {
          cursor: grab;
        }

        .flow-step-item:active {
          cursor: grabbing;
        }

        .drag-indicator {
          width: 24px;
          height: 24px;
          display: flex;
          align-items: center;
          justify-content: center;
          margin-right: 8px;
          border-radius: 4px;
          transition: background 0.2s;
          opacity: 0.6;
        }

        .flow-step-item:hover .drag-indicator {
          opacity: 1;
          background: #f0f0f0;
        }

        .step-number {
          width: 24px;
          height: 24px;
          border-radius: 50%;
          background: #fff;
          border: 2px solid #d9d9d9;
          display: flex;
          align-items: center;
          justify-content: center;
          font-size: 12px;
          font-weight: bold;
          color: #8c8c8c;
          margin-right: 12px;
          flex-shrink: 0;
        }

        .step-number.executing {
          background: #1677ff;
          border-color: #1677ff;
          color: #fff;
        }

        .expand-btn {
          width: 16px;
          height: 16px;
          display: flex;
          align-items: center;
          justify-content: center;
          margin-right: 8px;
          color: #8c8c8c;
          cursor: pointer;
        }

        .step-content {
          flex: 1;
          display: flex;
          align-items: center;
          gap: 12px;
          min-width: 0;
        }

        .step-icon {
          font-size: 18px;
          width: 28px;
          height: 28px;
          display: flex;
          align-items: center;
          justify-content: center;
          background: #f5f5f5;
          border-radius: 4px;
          flex-shrink: 0;
        }

        .step-info {
          flex: 1;
          min-width: 0;
        }

        .step-title {
          font-size: 14px;
          font-weight: 500;
          color: #262626;
          display: flex;
          align-items: center;
          gap: 8px;
        }

        .step-params {
          font-size: 12px;
          color: #8c8c8c;
          margin-top: 2px;
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
        }

        .executing-badge {
          font-size: 11px;
          padding: 2px 6px;
          background: #1677ff;
          color: #fff;
          border-radius: 10px;
        }

        .step-actions {
          display: flex;
          gap: 4px;
          opacity: 0;
          transition: opacity 0.2s;
        }

        .flow-step-item:hover .step-actions {
          opacity: 1;
        }

        .add-step-placeholder {
          margin-top: 16px;
        }

        .child-steps {
          width: 100%;
          margin-top: 8px;
          padding-left: 32px;
        }

        .child-step-item {
          position: relative;
        }

        .child-line {
          position: absolute;
          left: -16px;
          top: 0;
          bottom: 50%;
          width: 2px;
          background: #e8e8e8;
        }
      `}</style>
    </div>
  );
}
