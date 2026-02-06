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

interface DesktopClickConfigProps {
  visible: boolean;
  step: FlowStep;
  onClose: () => void;
  onSave: (params: any, description?: string) => void;
}

// 点击位置选项
const clickPositionOptions = [
  { value: 'center', label: '中心点', desc: '元素矩形区域的中心点' },
  { value: 'random', label: '随机位置', desc: '在元素矩形区域内随机选择' },
  { value: 'custom', label: '自定义', desc: '手动指定目标点' },
];

// 辅助按键选项
const modifierKeyOptions = [
  { value: 'none', label: '无' },
  { value: 'alt', label: 'Alt' },
  { value: 'ctrl', label: 'Ctrl' },
  { value: 'shift', label: 'Shift' },
  { value: 'win', label: 'Win' },
];

export default function DesktopClickConfig({
  visible,
  step,
  onClose,
  onSave,
}: DesktopClickConfigProps) {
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
    pageObjects,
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

  // 初始化表单值 - 只在visible或step变化时执行，不依赖elementLibrary
  useEffect(() => {
    if (visible && step) {
      const params = step.params || {};
      form.setFieldsValue({
        window_obj: params.window_obj || 'auto',
        element_id: params.element_id || '',
        simulate_human: params.simulate_human !== false,
        show_mouse_track: params.show_mouse_track || false,
        click_method: params.click_method || 'single',
        mouse_button: params.mouse_button || 'left',
        modifier_key: params.modifier_key || 'none',
        click_position: params.click_position || 'center',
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
      // 调用后端捕获API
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
      // 调用桌面元素捕获API
      const response = await fetch('http://127.0.0.1:8080/api/desktop/element/capture', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
          timeout: 60,
          capture_screenshot: true, // 请求截图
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
            screenshot: result.screenshot, // 保存截图
          },
          capturedAt: Date.now(),
          elementType: 'desktop',
          // 桌面元素特有的定位信息
          locatorSuggestions: elementData.locator_suggestions || [],
          boundingRectangle: elementData.bounding_rectangle,
        };
        
        // 打开元素编辑器让用户确认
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

  // 捕获新元素 - 显示选择对话框
  const handleCaptureElement = () => {
    // 默认使用桌面元素捕获（因为是桌面点击指令）
    handleCaptureDesktopElement();
  };

  // 保存配置
  const handleSave = () => {
    // 先检查是否选择了元素
    const elementId = form.getFieldValue('element_id');
    console.log('保存检查 - element_id:', elementId);
    console.log('保存检查 - selectedElement:', selectedElement);
    
    // 如果没有elementId但有selectedElement，使用selectedElement.id
    const finalElementId = elementId || selectedElement?.id;
    if (!finalElementId) {
      message.error('请选择操作目标（捕获或选择元素）');
      return;
    }
    
    form.validateFields()
      .then((values) => {
        console.log('保存配置，表单值:', values);
        const { description, ...params } = values;
        // 确保 element_id 被正确设置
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
    // 同时更新step的params，确保element_id被保存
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
    // 延迟后重新捕获
    setTimeout(() => {
      if (mode === 'deep') {
        handleCaptureDesktopElementDeep();
      } else if (mode === 'cv') {
        handleCaptureDesktopElementCV();
      } else {
        handleCaptureDesktopElement();
      }
    }, 300);
  };

  // 深度模式捕获（适用于Windows软件）
  const handleCaptureDesktopElementDeep = async () => {
    setLoading(true);
    message.loading({
      content: '深度模式：请移动鼠标到目标元素上，Ctrl+Shift+点击捕获',
      duration: 3,
    });
    
    try {
      const response = await fetch('http://127.0.0.1:8080/api/desktop/element/capture', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
          timeout: 60,
          capture_screenshot: true,
          mode: 'deep', // 深度模式
        }),
      });
      
      const result = await response.json();
      if (result.success && result.element) {
        const elementData = result.element;
        const newElement: ElementDefinition = {
          id: `desktop_el_${Date.now()}`,
          name: `${elementData.name || elementData.control_type}(深度)`,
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
            captureMode: 'deep',
          },
          capturedAt: Date.now(),
          elementType: 'desktop',
          locatorSuggestions: elementData.locator_suggestions || [],
          boundingRectangle: elementData.bounding_rectangle,
        };
        
        setCapturedElement(newElement);
        setElementScreenshot(result.screenshot || '');
        setEditorVisible(true);
        message.success('深度模式捕获成功');
      } else {
        message.info('元素捕获已取消或超时');
      }
    } catch (error) {
      message.error('深度捕获失败');
    } finally {
      setLoading(false);
    }
  };

  // CV智能模式捕获（基于图像识别）
  const handleCaptureDesktopElementCV = async () => {
    setLoading(true);
    message.loading({
      content: 'CV模式：请点击要捕获的元素区域（基于图像识别）',
      duration: 3,
    });
    
    try {
      const response = await fetch('http://127.0.0.1:8080/api/desktop/element/capture', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
          timeout: 60,
          capture_screenshot: true,
          mode: 'cv', // CV模式
        }),
      });
      
      const result = await response.json();
      if (result.success && result.element) {
        const elementData = result.element;
        const newElement: ElementDefinition = {
          id: `desktop_el_${Date.now()}`,
          name: `${elementData.name || 'CV元素'}(CV)`,
          selector: `cv_${Date.now()}`,
          selectorType: 'desktop',
          tagName: 'CVImage',
          attributes: {
            controlType: 'CVImage',
            processName: elementData.process_name,
            windowTitle: elementData.window_title,
            screenshot: result.screenshot,
            captureMode: 'cv',
            cvTemplate: elementData.cv_template,
          },
          capturedAt: Date.now(),
          elementType: 'desktop',
          boundingRectangle: elementData.bounding_rectangle,
        };
        
        setCapturedElement(newElement);
        setElementScreenshot(result.screenshot || '');
        setEditorVisible(true);
        message.success('CV模式捕获成功');
      } else {
        message.info('元素捕获已取消或超时');
      }
    } catch (error) {
      message.error('CV捕获失败');
    } finally {
      setLoading(false);
    }
  };

  // 元素编辑器 - 校验元素
  const handleValidateElement = async (element: ElementDefinition): Promise<boolean> => {
    try {
      // 显示提示，让用户知道正在高亮
      message.loading({ 
        content: '正在屏幕上高亮显示元素，请查看红框标记...', 
        duration: 3 
      });
      
      const response = await fetch('http://127.0.0.1:8080/api/desktop/element/validate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          element: {
            name: element.selector,
            control_type: element.tagName,
            automation_id: element.attributes?.automationId,
            class_name: element.attributes?.className,
            process_name: element.attributes?.processName,
          },
          highlight: true,  // 启用红框高亮
          highlight_duration: 3,  // 持续3秒
          highlight_flash: 3,  // 闪烁3次
        }),
      });
      
      const result = await response.json();
      
      // 显示高亮结果
      if (result.highlighted) {
        message.success('已在屏幕上用红框标记元素位置');
      } else if (result.found) {
        message.warning('找到元素但无法高亮显示');
      }
      
      return result.found || false;
    } catch (error) {
      console.error('校验元素失败:', error);
      return false;
    }
  };

  // 元素编辑器 - AI修复元素
  const handleRepairElement = async (element: ElementDefinition): Promise<ElementDefinition | null> => {
    try {
      message.loading({ content: 'AI正在分析并修复元素...', duration: 0 });
      
      const response = await fetch('http://127.0.0.1:8080/api/desktop/element/repair', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ element }),
      });
      
      message.destroy();
      const result = await response.json();
      
      if (result.success && result.element) {
        return result.element as ElementDefinition;
      }
      return null;
    } catch (error) {
      message.destroy();
      console.error('修复元素失败:', error);
      return null;
    }
  };

  if (!step) return null;

  return (
    <Modal
      title={
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <DesktopOutlined style={{ fontSize: 20, color: '#722ed1' }} />
          <div>
            <div style={{ fontSize: 16, fontWeight: 500 }}>{step.label}</div>
            <div style={{ fontSize: 12, color: '#8c8c8c' }}>
              点击桌面应用中的元素，如按钮、链接或其他可点击元素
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
                    name="click_method"
                    label="点击方式"
                  >
                    <Select>
                      <Option value="single">单击</Option>
                      <Option value="double">双击</Option>
                    </Select>
                  </Form.Item>
                </Col>
                <Col span={12}>
                  <Form.Item
                    name="mouse_button"
                    label="鼠标按钮"
                  >
                    <Select>
                      <Option value="left">左键</Option>
                      <Option value="right">右键</Option>
                      <Option value="middle">中键</Option>
                    </Select>
                  </Form.Item>
                </Col>
              </Row>

              <Row gutter={16}>
                <Col span={12}>
                  <Form.Item
                    name="click_position"
                    label="鼠标点击位置"
                  >
                    <Select>
                      {clickPositionOptions.map((opt) => (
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
                    name="modifier_key"
                    label="辅助按键"
                  >
                    <Select>
                      {modifierKeyOptions.map((opt) => (
                        <Option key={opt.value} value={opt.value}>{opt.label}</Option>
                      ))}
                    </Select>
                  </Form.Item>
                </Col>
              </Row>

              <Row gutter={16}>
                <Col span={12}>
                  <Form.Item
                    name="wait_timeout"
                    label="等待元素存在(秒)"
                  >
                    <InputNumber min={0} max={300} style={{ width: '100%' }} />
                  </Form.Item>
                </Col>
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
                    <div style={{ fontWeight: 500 }}>模拟人工点击</div>
                    <div style={{ fontSize: 12, color: '#8c8c8c' }}>
                      鼠标会模拟人工点击轨迹；如元素被遮挡，可取消勾选直接触发点击事件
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

      {/* 元素编辑器 - 捕获后自动弹出 */}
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
