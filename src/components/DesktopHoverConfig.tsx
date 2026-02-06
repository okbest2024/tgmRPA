import React, { useState, useEffect } from 'react';
import {
  Modal,
  Form,
  Select,
  Switch,
  Button,
  Space,
  Tooltip,
  message,
  Tabs,
  Input,
  InputNumber,
  Row,
  Col,
  Card,
  Tag,
  Empty,
} from 'antd';
import {
  DesktopOutlined,
  AimOutlined,
  PlayCircleOutlined,
  QuestionCircleOutlined,
  AppstoreOutlined,
  ReloadOutlined,
  PlusOutlined,
  CheckCircleOutlined,
  CloseCircleOutlined,
} from '@ant-design/icons';
import { useRPAStore, FlowStep } from '../store/rpaStore';
import type { ElementDefinition } from '../store/rpaStore';
import ElementEditorYingdao from './ElementEditorYingdao';

const { TabPane } = Tabs;
const { Option } = Select;

interface DesktopHoverConfigProps {
  visible: boolean;
  step: FlowStep;
  onClose: () => void;
  onSave: (params: any, description?: string) => void;
}

// 悬停位置选项
const hoverPositionOptions = [
  { value: 'center', label: '中心点', desc: '元素矩形区域的中心点' },
  { value: 'random', label: '随机位置', desc: '在元素矩形区域内随机选择' },
  { value: 'custom', label: '自定义', desc: '手动指定目标点' },
];

export default function DesktopHoverConfig({
  visible,
  step,
  onClose,
  onSave,
}: DesktopHoverConfigProps) {
  const [form] = Form.useForm();
  const [activeTab, setActiveTab] = useState('general');
  const [selectedElement, setSelectedElement] = useState<ElementDefinition | null>(null);
  const [loading, setLoading] = useState(false);
  
  // ElementEditor 状态
  const [editorVisible, setEditorVisible] = useState(false);
  const [capturedElement, setCapturedElement] = useState<ElementDefinition | null>(null);
  const [elementScreenshot, setElementScreenshot] = useState<string>('');

  const {
    elementLibrary,
    variables,
  } = useRPAStore();

  // 获取窗口对象选项（变量中类型为窗口的）
  const windowObjectOptions = [
    { value: 'auto', label: '根据操作目标自动匹配' },
    ...variables
      .filter((v: any) => v.type === 'window' || v.name.toLowerCase().includes('window'))
      .map((v: any) => ({
        value: v.name,
        label: v.name,
      })),
  ];

  // 初始化表单值 - 只在visible或step变化时执行
  useEffect(() => {
    if (visible && step) {
      const params = step.params || {};
      form.setFieldsValue({
        window_obj: params.window_obj || 'auto',
        element_id: params.element_id || '',
        simulate_human: params.simulate_human !== false,
        show_mouse_track: params.show_mouse_track || false,
        hover_position: params.hover_position || 'center',
        wait_timeout: params.wait_timeout ?? 10,
        delay_after: params.delay_after ?? 0,
        description: step.description || '',
      });

      // 如果有已选元素，查找元素信息
      if (params.element_id) {
        const element = elementLibrary.find((e) => e.id === params.element_id);
        setSelectedElement(element || null);
      } else {
        setSelectedElement(null);
      }
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [visible, step, form]);

  // 监听selectedElement变化，确保表单同步
  useEffect(() => {
    if (selectedElement) {
      form.setFieldsValue({ element_id: selectedElement.id });
    }
  }, [selectedElement, form]);

  // 选择元素
  const handleSelectElement = (element: ElementDefinition) => {
    console.log('选择元素:', element);
    setSelectedElement(element);
    form.setFieldsValue({ element_id: element.id });
    console.log('设置element_id:', element.id);
  };

  // 移除元素选择
  const handleRemoveElement = () => {
    setSelectedElement(null);
    form.setFieldsValue({ element_id: '' });
  };

  // 捕获网页元素
  const handleCaptureWebElement = async () => {
    setLoading(true);
    message.loading('请在浏览器中按 Ctrl+Shift 并点击元素进行捕获', 3);
    
    try {
      const response = await fetch('http://127.0.0.1:8080/api/element/capture', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ timeout: 60 }),
      });
      
      const result = await response.json();
      if (result.success && result.element) {
        const newElement: ElementDefinition = {
          id: `web_el_${Date.now()}`,
          name: result.element.name || result.element.cssSelector,
          selector: result.element.cssSelector || result.element.xpath,
          selectorType: result.element.cssSelector ? 'css' : 'xpath',
          tagName: result.element.tag || 'unknown',
          attributes: result.element.attributes || {},
          capturedAt: Date.now(),
          elementType: 'web',
        };
        
        useRPAStore.getState().addElement(newElement);
        handleSelectElement(newElement);
        message.success('网页元素捕获成功');
      } else {
        message.info('元素捕获已取消或超时');
      }
    } catch (error) {
      message.error('元素捕获失败，请确保Python服务已启动');
    } finally {
      setLoading(false);
    }
  };

  // 捕获桌面程序元素 - 影刀风格
  const handleCaptureDesktopElement = async () => {
    setLoading(true);
    message.loading({
      content: '请移动鼠标到Windows程序元素上，Ctrl+Shift+点击捕获，ESC退出',
      duration: 3,
    });
    
    try {
      const response = await fetch('http://127.0.0.1:8080/api/desktop/element/capture', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
          timeout: 60,
          capture_screenshot: true,
        }),
      });
      
      const result = await response.json();
      console.log('捕获结果:', result);
      if (result.success && result.element) {
        const elementData = result.element;
        const displayName = elementData.name || elementData.control_type;
        
        console.log('截图数据:', result.screenshot ? `有(${result.screenshot.length}字符)` : '无');
        
        const newElement: ElementDefinition = {
          id: `desktop_el_${Date.now()}`,
          name: `${displayName}(${elementData.control_type})`,
          selector: elementData.name || elementData.automation_id,
          selectorType: 'desktop',
          tagName: elementData.control_type,
          attributes: {
            controlType: elementData.control_type,
            automationId: elementData.automation_id,
            className: elementData.class_name,
            processName: elementData.process_name,
            windowTitle: elementData.window_title,
            path: elementData.path,
            screenshot: result.screenshot,
          },
          capturedAt: Date.now(),
          elementType: 'desktop',
          locatorSuggestions: elementData.locator_suggestions || [],
          boundingRectangle: elementData.bounding_rectangle,
        };
        
        setCapturedElement(newElement);
        setElementScreenshot(result.screenshot || '');
        setEditorVisible(true);
      } else {
        message.info('元素捕获已取消或超时');
      }
    } catch (error) {
      message.error('桌面元素捕获失败，请确保Python服务已启动且运行环境为Windows');
    } finally {
      setLoading(false);
    }
  };

  // 捕获新元素
  const handleCaptureElement = () => {
    handleCaptureDesktopElement();
  };

  // 保存配置
  const handleSave = () => {
    const elementId = form.getFieldValue('element_id');
    console.log('保存检查 - element_id:', elementId);
    console.log('保存检查 - selectedElement:', selectedElement);
    
    const finalElementId = elementId || selectedElement?.id;
    if (!finalElementId) {
      message.error('请选择操作目标（捕获或选择元素）');
      return;
    }
    
    form.validateFields()
      .then((values) => {
        console.log('保存配置，表单值:', values);
        const { description, ...params } = values;
        params.element_id = finalElementId;
        console.log('最终保存的params:', params);
        onSave(params, description);
        message.success('配置已保存');
        onClose();
      })
      .catch((errorInfo) => {
        console.error('表单验证失败:', errorInfo);
        message.error('请检查必填项是否填写完整');
      });
  };

  // 运行当前指令
  const handleRunCurrent = () => {
    message.info('单步执行功能开发中...');
  };

  // 元素编辑器 - 保存元素
  const handleEditorSave = (element: ElementDefinition) => {
    useRPAStore.getState().addElement(element);
    handleSelectElement(element);
    if (step) {
      step.params = { ...step.params, element_id: element.id };
    }
    message.success(
      <span>
        元素 <strong>{element.name}</strong> 已保存并自动选择为操作目标
      </span>,
      3
    );
  };

  // 元素编辑器 - 重新捕获
  const handleEditorRecapture = (mode: 'normal' | 'deep' | 'cv' = 'normal') => {
    setEditorVisible(false);
    setTimeout(() => {
      handleCaptureDesktopElement();
    }, 300);
  };

  // 验证元素
  const handleValidateElement = async (element: ElementDefinition): Promise<boolean> => {
    try {
      message.loading('正在验证元素...', 1);
      const response = await fetch('http://127.0.0.1:8080/api/element/validate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ element }),
      });
      
      const result = await response.json();
      if (result.valid) {
        message.success('元素验证通过！');
        return true;
      } else {
        message.warning(`元素验证失败: ${result.message}`);
        return false;
      }
    } catch (error) {
      message.error('验证请求失败');
      return false;
    }
  };

  // 修复元素
  const handleRepairElement = async (element: ElementDefinition): Promise<ElementDefinition | null> => {
    try {
      message.loading('正在尝试修复元素...', 1);
      const response = await fetch('http://127.0.0.1:8080/api/element/repair', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ element }),
      });
      
      const result = await response.json();
      if (result.success && result.repaired_element) {
        const repaired = result.repaired_element;
        useRPAStore.getState().updateElement(element.id, repaired);
        setSelectedElement({ ...element, ...repaired });
        message.success('元素已修复！');
        return { ...element, ...repaired };
      } else {
        message.warning(`无法修复: ${result.message}`);
        return null;
      }
    } catch (error) {
      message.error('修复请求失败');
      return null;
    }
  };

  return (
    <Modal
      title={
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <DesktopOutlined style={{ fontSize: 20, color: '#722ed1' }} />
          <div>
            <div style={{ fontSize: 16, fontWeight: 500 }}>{step.label}</div>
            <div style={{ fontSize: 12, color: '#8c8c8c' }}>
              将鼠标悬停在桌面应用元素上，触发悬停效果或显示提示信息
            </div>
          </div>
        </div>
      }
      open={visible}
      onCancel={onClose}
      width={700}
      destroyOnClose
      zIndex={8888}
      footer={
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <Button 
            icon={<PlayCircleOutlined />}
            onClick={handleRunCurrent}
          >
            运行指令
          </Button>
          <Space>
            <Button onClick={onClose}>取消</Button>
            <Button type="primary" onClick={handleSave} style={{ backgroundColor: '#ff4d4f', borderColor: '#ff4d4f' }}>
              确定
            </Button>
          </Space>
        </div>
      }
    >
      <Tabs 
        activeKey={activeTab} 
        onChange={setActiveTab}
        type="card"
        style={{ marginTop: -16 }}
      >
        <TabPane tab="常规" key="general">
          <Form
            form={form}
            layout="vertical"
            style={{ paddingTop: 16 }}
          >
            {/* 指令输入部分 */}
            <div style={{ marginBottom: 24 }}>
              <div style={{ 
                fontSize: 14, 
                fontWeight: 500, 
                color: '#262626',
                marginBottom: 16,
                paddingLeft: 8,
                borderLeft: '3px solid #722ed1'
              }}>
                指令输入
              </div>

              {/* 窗口对象 */}
              <Form.Item
                name="window_obj"
                label={
                  <span>
                    窗口对象
                    <Tooltip title="指定要操作的窗口，选择已获取的窗口对象或自动匹配">
                      <QuestionCircleOutlined style={{ marginLeft: 4, color: '#bfbfbf' }} />
                    </Tooltip>
                  </span>
                }
                rules={[{ required: true, message: '请选择窗口对象' }]}
              >
                <Select
                  placeholder="选择窗口对象"
                  dropdownRender={(menu) => (
                    <>
                      {menu}
                      <div style={{ padding: '8px 12px', borderTop: '1px solid #f0f0f0', marginTop: 4 }}>
                        <Button type="link" icon={<ReloadOutlined />} size="small">
                          刷新窗口列表
                        </Button>
                      </div>
                    </>
                  )}
                >
                  {windowObjectOptions.map((opt) => (
                    <Option key={opt.value} value={opt.value}>
                      {opt.label}
                    </Option>
                  ))}
                </Select>
              </Form.Item>

              {/* 操作目标 - 元素ID存储 */}
              <Form.Item name="element_id" hidden>
                <Input />
              </Form.Item>
              
              {/* 操作目标 - 显示区域 */}
              <Form.Item
                label={
                  <span>
                    操作目标
                    <Tooltip title="从元素库选择已捕获的元素，或捕获新元素">
                      <QuestionCircleOutlined style={{ marginLeft: 4, color: '#bfbfbf' }} />
                    </Tooltip>
                  </span>
                }
                required
              >
                {selectedElement ? (
                  <Card 
                    size="small" 
                    style={{ 
                      background: '#f6ffed', 
                      borderColor: '#52c41a',
                      marginBottom: 8,
                      boxShadow: '0 2px 8px rgba(82, 196, 26, 0.15)'
                    }}
                    bodyStyle={{ padding: '12px' }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                        <div style={{ 
                          width: 36, 
                          height: 36, 
                          borderRadius: 4, 
                          background: '#52c41a',
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'center'
                        }}>
                          <AimOutlined style={{ color: '#fff', fontSize: 18 }} />
                        </div>
                        <div>
                          <div style={{ fontWeight: 500, color: '#262626', fontSize: 14 }}>
                            {selectedElement.name}
                          </div>
                          <div style={{ fontSize: 12, color: '#8c8c8c', marginTop: 2 }}>
                            {selectedElement.elementType === 'desktop' ? '桌面元素' : '网页元素'}
                            {selectedElement.tagName && ` · ${selectedElement.tagName}`}
                            {selectedElement.attributes?.processName && ` · ${selectedElement.attributes.processName}`}
                          </div>
                        </div>
                      </div>
                      <Button 
                        type="text" 
                        danger 
                        icon={<CloseCircleOutlined />}
                        onClick={handleRemoveElement}
                      >
                        移除
                      </Button>
                    </div>
                  </Card>
                ) : (
                  <div style={{ 
                    padding: '20px', 
                    background: '#fafafa', 
                    border: '1px dashed #d9d9d9',
                    borderRadius: 4,
                    textAlign: 'center',
                    color: '#8c8c8c',
                    marginBottom: 8
                  }}>
                    <AimOutlined style={{ fontSize: 24, marginBottom: 8 }} />
                    <div>未选择元素</div>
                  </div>
                )}
                
                <Button 
                  type="dashed" 
                  icon={<AppstoreOutlined />}
                  onClick={() => setActiveTab('element')}
                  style={{ marginRight: 8 }}
                >
                  去元素库选择
                </Button>
                <Button 
                  type="primary" 
                  icon={<PlusOutlined />}
                  onClick={handleCaptureElement}
                  loading={loading}
                >
                  捕获新元素
                </Button>
              </Form.Item>

              <Row gutter={16}>
                <Col span={12}>
                  <Form.Item
                    name="hover_position"
                    label="鼠标悬停位置"
                  >
                    <Select>
                      {hoverPositionOptions.map((opt) => (
                        <Option key={opt.value} value={opt.value}>
                          <div>{opt.label}</div>
                          <div style={{ fontSize: 12, color: '#8c8c8c' }}>{opt.desc}</div>
                        </Option>
                      ))}
                    </Select>
                  </Form.Item>
                </Col>
                <Col span={12}>
                  <Form.Item
                    name="wait_timeout"
                    label="等待元素存在(秒)"
                  >
                    <InputNumber min={0} max={300} style={{ width: '100%' }} />
                  </Form.Item>
                </Col>
              </Row>

              <Row gutter={16}>
                <Col span={12}>
                  <Form.Item
                    name="delay_after"
                    label="执行后延迟(秒)"
                  >
                    <InputNumber min={0} max={60} style={{ width: '100%' }} />
                  </Form.Item>
                </Col>
              </Row>

              <Form.Item
                name="simulate_human"
                valuePropName="checked"
              >
                <div style={{ 
                  padding: '12px 16px', 
                  background: '#f6ffed', 
                  borderRadius: 4,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between'
                }}>
                  <div>
                    <div style={{ fontWeight: 500 }}>模拟人工移动</div>
                    <div style={{ fontSize: 12, color: '#8c8c8c' }}>
                      鼠标会模拟人工移动轨迹；如元素被遮挡，可取消勾选直接移动到目标位置
                    </div>
                  </div>
                  <Switch defaultChecked />
                </div>
              </Form.Item>

              <Form.Item
                name="show_mouse_track"
                valuePropName="checked"
              >
                <div style={{ 
                  padding: '12px 16px', 
                  background: '#f5f5f5', 
                  borderRadius: 4,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between'
                }}>
                  <div>
                    <div style={{ fontWeight: 500 }}>显示鼠标移动轨迹</div>
                    <div style={{ fontSize: 12, color: '#8c8c8c' }}>
                      勾选显示完整鼠标移动轨迹，取消勾选直接显示最终结果
                    </div>
                  </div>
                  <Switch />
                </div>
              </Form.Item>
            </div>

            {/* 备注说明 */}
            <div style={{ marginTop: 24 }}>
              <div style={{ 
                fontSize: 14, 
                fontWeight: 500, 
                color: '#262626',
                marginBottom: 16,
                paddingLeft: 8,
                borderLeft: '3px solid #722ed1'
              }}>
                备注说明
              </div>
              <Form.Item name="description">
                <Input.TextArea 
                  placeholder="添加备注说明..." 
                  rows={2}
                />
              </Form.Item>
            </div>
          </Form>
        </TabPane>

        <TabPane tab="元素库" key="element">
          <div style={{ paddingTop: 16 }}>
            <div style={{ marginBottom: 16, display: 'flex', gap: 8 }}>
              <Button 
                type="primary" 
                icon={<DesktopOutlined />}
                onClick={handleCaptureDesktopElement}
                loading={loading}
              >
                捕获桌面元素
              </Button>
              <Button 
                onClick={handleCaptureWebElement}
                loading={loading}
              >
                捕获网页元素
              </Button>
            </div>

            {elementLibrary.length === 0 ? (
              <Empty 
                description="暂无捕获的元素" 
                image={Empty.PRESENTED_IMAGE_SIMPLE}
              >
                <Button type="primary" onClick={handleCaptureElement}>
                  立即捕获
                </Button>
              </Empty>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                {elementLibrary.map((element) => (
                  <Card
                    key={element.id}
                    size="small"
                    hoverable
                    style={{
                      cursor: 'pointer',
                      borderColor: selectedElement?.id === element.id ? '#52c41a' : undefined,
                      background: selectedElement?.id === element.id ? '#f6ffed' : undefined,
                    }}
                    onClick={() => handleSelectElement(element)}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                        <AimOutlined style={{ color: '#722ed1' }} />
                        <div>
                          <div style={{ fontWeight: 500 }}>{element.name}</div>
                          <div style={{ fontSize: 12, color: '#8c8c8c' }}>
                            {element.tagName} • {element.selector?.substring(0, 40)}...
                          </div>
                        </div>
                      </div>
                      {selectedElement?.id === element.id && (
                        <Tag color="success" icon={<CheckCircleOutlined />}>已选择</Tag>
                      )}
                    </div>
                  </Card>
                ))}
              </div>
            )}

            <div style={{ marginTop: 16, textAlign: 'center' }}>
              <Button type="primary" onClick={() => setActiveTab('general')}>
                返回配置
              </Button>
            </div>
          </div>
        </TabPane>

        <TabPane tab="高级" key="advanced">
          <Form layout="vertical" style={{ paddingTop: 16 }}>
            <Form.Item 
              label="执行前等待(秒)"
              tooltip="在执行此指令前等待的时间"
            >
              <InputNumber min={0} max={60} defaultValue={0} style={{ width: '100%' }} />
            </Form.Item>
            <Form.Item 
              label="超时时间(秒)"
              tooltip="指令执行的超时时间"
            >
              <InputNumber min={1} max={300} defaultValue={30} style={{ width: '100%' }} />
            </Form.Item>
          </Form>
        </TabPane>

        <TabPane tab="错误处理" key="error">
          <Form layout="vertical" style={{ paddingTop: 16 }}>
            <Form.Item label="错误处理方式">
              <Select defaultValue="stop">
                <Option value="stop">停止流程</Option>
                <Option value="continue">继续执行</Option>
                <Option value="retry">重试</Option>
              </Select>
            </Form.Item>
            <Form.Item label="执行错误时截图">
              <Switch defaultChecked={true} />
            </Form.Item>
          </Form>
        </TabPane>
      </Tabs>

      {/* 元素编辑器 */}
      <ElementEditorYingdao
        key={capturedElement?.id || 'empty'}
        visible={editorVisible}
        element={capturedElement}
        screenshot={elementScreenshot}
        onClose={() => setEditorVisible(false)}
        onSave={handleEditorSave}
        onRecapture={(mode) => handleEditorRecapture(mode)}
        onValidate={handleValidateElement}
        onRepair={handleRepairElement}
      />
    </Modal>
  );
}
