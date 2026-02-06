import React, { useState, useEffect } from 'react';
import {
  Modal,
  Form,
  Input,
  Button,
  Space,
  Tabs,
  Tag,
  message,
  Spin,
  Empty,
  Checkbox,
  Table,
  Select,
  Tooltip,
  Divider,
  Row,
  Col,
} from 'antd';

const { TabPane } = Tabs;
const { Option } = Select;

import {
  ReloadOutlined,
  CheckCircleOutlined,
  EyeOutlined,
  EditOutlined,
  ScanOutlined,
  AimOutlined,
  CopyOutlined,
  CheckOutlined,
  CloseOutlined,
} from '@ant-design/icons';
import type { ElementDefinition } from '../store/rpaStore';

interface ElementEditorProps {
  visible: boolean;
  element: ElementDefinition | null;
  screenshot?: string;
  onClose: () => void;
  onSave: (element: ElementDefinition) => void;
  onRecapture: (mode?: 'normal' | 'deep' | 'cv') => void;
  onValidate?: (element: ElementDefinition) => Promise<boolean>;
  onRepair?: (element: ElementDefinition) => Promise<ElementDefinition | null>;
}

/**
 * 元素编辑器 - 影刀风格
 * 参考影刀RPA元素编辑器设计
 */
export default function ElementEditor({
  visible,
  element,
  screenshot,
  onClose,
  onSave,
  onRecapture,
  onValidate,
  onRepair,
}: ElementEditorProps) {
  const [form] = Form.useForm();
  const [activeTab, setActiveTab] = useState('preview');
  const [validating, setValidating] = useState(false);
  const [validationResult, setValidationResult] = useState<{
    success: boolean;
    message: string;
  } | null>(null);
  const [imageLoaded, setImageLoaded] = useState(false);
  const [selectedPath, setSelectedPath] = useState<string[]>([]);

  // 初始化
  useEffect(() => {
    if (visible && element) {
      form.setFieldsValue({
        name: element.name,
      });
      setValidationResult(null);
      setImageLoaded(false);
      // 默认选中所有路径节点
      const pathParts = element.attributes?.path?.split(' > ') || [];
      setSelectedPath(pathParts.filter(Boolean));
    }
  }, [visible, element, form]);

  // 校验元素
  const handleValidate = async () => {
    if (!element || !onValidate) {
      message.info('暂不支持校验此类型元素');
      return;
    }

    setValidating(true);
    setValidationResult(null);
    message.loading({ content: '正在校验元素...', duration: 0 });

    try {
      const success = await onValidate(element);
      message.destroy();
      setValidationResult({
        success,
        message: success ? '校验通过' : '校验失败',
      });

      if (success) {
        message.success('元素校验通过');
      } else {
        message.warning('元素校验失败，建议重新捕获');
      }
    } catch (error) {
      message.destroy();
      setValidationResult({
        success: false,
        message: '校验出错',
      });
      message.error('校验失败');
    } finally {
      setValidating(false);
    }
  };

  // 保存元素
  const handleSave = () => {
    form.validateFields().then((values) => {
      if (element) {
        const updatedElement: ElementDefinition = {
          ...element,
          name: values.name,
        };
        onSave(updatedElement);
        message.success('元素已保存');
        onClose();
      }
    });
  };

  // 解析元素路径为层级结构
  const parseElementPath = () => {
    if (!element?.attributes?.path) return [];
    
    const path = element.attributes.path;
    const parts = path.split(' > ').filter(Boolean);
    
    return parts.map((part, index) => {
      // 解析类似 "播放(ButtonControl)" 的格式
      const match = part.match(/(.+)?\(([^)]+)\)/);
      const name = match ? match[1] || '' : part;
      const controlType = match ? match[2] : '';
      
      return {
        key: index.toString(),
        level: index,
        name: name || controlType,
        controlType,
        fullPath: part,
      };
    });
  };

  // 渲染截图预览（影刀风格）
  const renderScreenshot = () => {
    // 优先使用 props 传入的 screenshot，否则使用 element.attributes.screenshot
    const imageSrc = screenshot || element?.attributes?.screenshot;
    const hasHighlight = element?.boundingRectangle;

    console.log('renderScreenshot:', { screenshot, elementScreenshot: element?.attributes?.screenshot, imageSrc });

    if (!imageSrc) {
      return (
        <Empty
          image={Empty.PRESENTED_IMAGE_SIMPLE}
          description="暂无截图"
          style={{ padding: '60px 0' }}
        />
      );
    }

    return (
      <div style={{ 
        display: 'flex', 
        justifyContent: 'center', 
        alignItems: 'center',
        minHeight: 300,
        background: '#f5f5f5',
        borderRadius: 4,
        padding: 20,
      }}>
        <div style={{ position: 'relative', display: 'inline-block' }}>
          <img
            src={imageSrc}
            alt="元素截图"
            style={{
              maxWidth: '100%',
              maxHeight: 300,
              borderRadius: 4,
              boxShadow: '0 2px 8px rgba(0,0,0,0.1)',
            }}
            onLoad={() => setImageLoaded(true)}
          />

          {/* 红色高亮框 - 相对于截图的位置（截图包含元素周围50px的上下文） */}
          {hasHighlight && (
            <div
              style={{
                position: 'absolute',
                left: '50px',  // 截图从元素位置向左偏移了50px
                top: '50px',   // 截图从元素位置向上偏移了50px
                width: `${element.boundingRectangle.width || 0}px`,
                height: `${element.boundingRectangle.height || 0}px`,
                border: '2px solid #ff4d4f',
                borderRadius: 2,
                backgroundColor: 'rgba(255, 77, 79, 0.1)',
                pointerEvents: 'none',
              }}
            />
          )}
        </div>
      </div>
    );
  };

  // 渲染元素层级路径（影刀风格）
  const renderElementPath = () => {
    const pathData = parseElementPath();
    
    if (pathData.length === 0) {
      return <Empty description="暂无路径信息" />;
    }

    const columns = [
      {
        title: '元素层级',
        dataIndex: 'name',
        key: 'name',
        render: (text: string, record: any) => (
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <Checkbox 
              checked={selectedPath.includes(record.fullPath)}
              onChange={(e) => {
                if (e.target.checked) {
                  setSelectedPath([...selectedPath, record.fullPath]);
                } else {
                  setSelectedPath(selectedPath.filter(p => p !== record.fullPath));
                }
              }}
            />
            <span style={{ 
              fontFamily: 'monospace',
              paddingLeft: record.level * 20,
              color: record.level === pathData.length - 1 ? '#1890ff' : '#666'
            }}>
              {record.level > 0 && '└─ '}
              &lt;{record.controlType || 'Unknown'}
              {record.name && ` uia-name="${record.name}"`}
              /&gt;
            </span>
          </div>
        ),
      },
    ];

    return (
      <div>
        <div style={{ marginBottom: 16, color: '#666', fontSize: 12 }}>
          勾选参与定位的元素节点（建议保留关键层级）
        </div>
        <Table
          dataSource={pathData}
          columns={columns}
          pagination={false}
          size="small"
          bordered
          rowKey="key"
        />
      </div>
    );
  };

  // 渲染属性编辑（影刀风格）
  const renderAttributeEditor = () => {
    const attrs = element?.attributes || {};
    const properties = [
      { key: 'controlType', label: '控件类型', value: attrs.controlType },
      { key: 'name', label: '名称', value: element?.name },
      { key: 'automationId', label: 'Automation ID', value: attrs.automationId },
      { key: 'className', label: '类名', value: attrs.className },
      { key: 'processName', label: '进程名', value: attrs.processName },
      { key: 'windowTitle', label: '窗口标题', value: attrs.windowTitle },
    ].filter(p => p.value);

    return (
      <div>
        <div style={{ marginBottom: 16 }}>
          <h4 style={{ marginBottom: 12, color: '#262626' }}>元素属性</h4>
          <Row gutter={[16, 16]}>
            {properties.map(prop => (
              <Col span={12} key={prop.key}>
                <div style={{ 
                  padding: '12px 16px', 
                  background: '#f5f5f5', 
                  borderRadius: 4,
                  border: '1px solid #e8e8e8'
                }}>
                  <div style={{ fontSize: 12, color: '#8c8c8c', marginBottom: 4 }}>
                    {prop.label}
                  </div>
                  <div style={{ 
                    fontSize: 14, 
                    color: '#262626',
                    fontFamily: 'monospace',
                    wordBreak: 'break-all'
                  }}>
                    {prop.value}
                  </div>
                </div>
              </Col>
            ))}
          </Row>
        </div>

        <Divider />

        <div>
          <h4 style={{ marginBottom: 12, color: '#262626' }}>定位方式</h4>
          <Table
            dataSource={element?.locatorSuggestions?.map((sugg, index) => ({
              key: index,
              type: sugg.type,
              value: sugg.value,
              priority: sugg.priority,
            })) || []}
            columns={[
              { title: '属性', dataIndex: 'type', key: 'type', width: 120 },
              { title: '值', dataIndex: 'value', key: 'value' },
              { 
                title: '优先级', 
                dataIndex: 'priority', 
                key: 'priority',
                width: 100,
                render: (priority: string) => (
                  <Tag color={priority === 'high' ? 'red' : 'default'}>
                    {priority === 'high' ? '高' : '低'}
                  </Tag>
                )
              },
            ]}
            pagination={false}
            size="small"
            bordered
          />
        </div>
      </div>
    );
  };

  if (!element) {
    return (
      <Modal
        title="元素编辑器"
        open={visible}
        onCancel={onClose}
        width={700}
        footer={null}
      >
        <Empty description="暂无元素数据" />
      </Modal>
    );
  }

  return (
    <Modal
      title={null}
      open={visible}
      onCancel={onClose}
      width={800}
      destroyOnClose
      footer={null}
      bodyStyle={{ padding: 0 }}
      zIndex={9999}
      style={{ top: 20 }}
      maskStyle={{ zIndex: 9998 }}
    >
      {/* 头部 - 元素名称和按钮 */}
      <div style={{ 
        padding: '16px 24px', 
        borderBottom: '1px solid #e8e8e8',
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <ScanOutlined style={{ fontSize: 20, color: '#722ed1' }} />
          <span style={{ fontSize: 16, fontWeight: 500 }}>元素编辑器</span>
        </div>
        <Space>
          <Button 
            icon={<ReloadOutlined />}
            onClick={() => onRecapture('normal')}
          >
            重新捕获
          </Button>
          <Button 
            icon={<ScanOutlined />}
            onClick={() => onRecapture('deep')}
          >
            捕获相似元素
          </Button>
        </Space>
      </div>

      {/* 元素名称输入 */}
      <div style={{ padding: '16px 24px', borderBottom: '1px solid #e8e8e8' }}>
        <Form form={form} layout="inline">
          <Form.Item
            label="元素名称"
            name="name"
            rules={[{ required: true, message: '请输入元素名称' }]}
            style={{ marginBottom: 0, flex: 1 }}
          >
            <Input 
              placeholder="例如：按钮_播放" 
              style={{ width: 300 }}
              prefix={<EditOutlined />}
            />
          </Form.Item>
        </Form>
      </div>

      {/* 标签页 */}
      <Tabs 
        activeKey={activeTab} 
        onChange={setActiveTab}
        type="card"
        style={{ margin: '0 24px' }}
        tabBarExtraContent={
          <Button
            type="link"
            icon={validationResult?.success ? <CheckOutlined style={{ color: '#52c41a' }} /> : <CheckCircleOutlined />}
            onClick={handleValidate}
            loading={validating}
            disabled={!onValidate}
            style={{ color: validationResult?.success ? '#52c41a' : undefined }}
          >
            {validationResult?.message || '校验元素'}
          </Button>
        }
      >
        <TabPane 
          tab={
            <span>
              <EyeOutlined /> 预览
            </span>
          } 
          key="preview"
        >
          <div style={{ padding: '16px 0' }}>
            {renderScreenshot()}
          </div>
        </TabPane>

        <TabPane 
          tab={
            <span>
              <EditOutlined /> 编辑
            </span>
          } 
          key="edit"
        >
          <div style={{ padding: '16px 0' }}>
            <Row gutter={24}>
              <Col span={12}>
                <h4 style={{ marginBottom: 12, color: '#262626' }}>元素路径</h4>
                {renderElementPath()}
              </Col>
              <Col span={12}>
                {renderAttributeEditor()}
              </Col>
            </Row>
          </div>
        </TabPane>
      </Tabs>

      {/* 底部按钮 */}
      <div style={{ 
        padding: '16px 24px', 
        borderTop: '1px solid #e8e8e8',
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
      }}>
        <Button>帮助</Button>
        <Space>
          <Button onClick={onClose}>取消</Button>
          <Button 
            type="primary" 
            onClick={handleSave}
            style={{ backgroundColor: '#ff4d4f', borderColor: '#ff4d4f' }}
          >
            完成
          </Button>
        </Space>
      </div>
    </Modal>
  );
}
