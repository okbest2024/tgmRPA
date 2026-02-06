import React, { useState, useEffect } from 'react';
import {
  Modal,
  Form,
  Input,
  Select,
  InputNumber,
  Switch,
  Tabs,
  Button,
  Space,
  Tooltip,
  message,
  Radio,
  Typography,
  Card,
  Tag,
  Divider,
  Checkbox,
  Popover,
  List,
} from 'antd';
import {
  QuestionCircleOutlined,
  PlayCircleOutlined,
  GlobalOutlined,
  EditOutlined,
  AimOutlined,
  PlusOutlined,
  CheckCircleOutlined,
  DatabaseOutlined,
  EyeOutlined,
  SettingOutlined,
} from '@ant-design/icons';
import { useRPAStore, FlowStep, ElementDefinition } from '../store/rpaStore';
import ElementEditor from './ElementEditor';

const { TabPane } = Tabs;
const { TextArea } = Input;
const { Option } = Select;
const { Text, Title } = Typography;

interface WebTypeConfigProps {
  visible: boolean;
  step: FlowStep | null;
  onClose: () => void;
  onSave: (params: any, description?: string) => void;
}

export default function WebTypeConfig({ visible, step, onClose, onSave }: WebTypeConfigProps) {
  const [form] = Form.useForm();
  const [activeTab, setActiveTab] = useState('general');
  const [selectedElement, setSelectedElement] = useState<ElementDefinition | null>(null);
  const [isCapturing, setIsCapturing] = useState(false);
  const [inputMethod, setInputMethod] = useState('simulate');
  const [webPageVar, setWebPageVar] = useState('web_page');
  const [elementEditorVisible, setElementEditorVisible] = useState(false);
  const [elementLibraryVisible, setElementLibraryVisible] = useState(false);
  
  // 从store获取元素库和操作方法
  const { 
    elementLibrary, 
    pageObjects, 
    addElement, 
    updateElement 
  } = useRPAStore();

  useEffect(() => {
    if (visible && step) {
      const params = step.params || {};
      form.setFieldsValue({
        web_page: params.web_page || 'web_page',
        selector: params.selector || '',
        selector_type: params.selector_type || 'css',
        text: params.text || '',
        append: params.append || false,
        input_method: params.input_method || 'simulate',
        press_enter: params.press_enter || false,
        clear_first: params.clear_first !== false,
        click_before: params.click_before !== false,
        enable_validation: params.enable_validation || false,
        wait_timeout: params.wait_timeout || 10,
        key_interval: params.key_interval || 10,
        description: step.description || '',
      });
      setInputMethod(params.input_method || 'simulate');
      setWebPageVar(params.web_page || 'web_page');
      
      // 如果有已选择的元素，从store中恢复
      if (params.element_id) {
        const element = elementLibrary.find(e => e.id === params.element_id);
        if (element) setSelectedElement(element);
      }
    }
  }, [visible, step, form, elementLibrary]);

  const handleOk = () => {
    form.validateFields().then((values) => {
      const { description, ...params } = values;
      
      // 如果有选择的元素，添加元素信息到参数
      if (selectedElement) {
        params.element_id = selectedElement.id;
        params.element_name = selectedElement.name;
        params.selector = selectedElement.selector;
        params.selector_type = selectedElement.selectorType;
      }
      
      onSave(params, description);
      message.success('配置已保存');
      onClose();
    });
  };

  // 打开元素编辑器
  const handleEditElement = () => {
    if (selectedElement) {
      setElementEditorVisible(true);
    } else {
      message.warning('请先选择一个元素');
    }
  };

  // 保存编辑后的元素
  const handleSaveElement = (element: ElementDefinition) => {
    updateElement(element.id, element);
    setSelectedElement(element);
    setElementEditorVisible(false);
    message.success('元素已更新');
  };

  // 从元素库选择元素
  const handleSelectFromLibrary = (elementId: string) => {
    const element = elementLibrary.find(e => e.id === elementId);
    if (element) {
      setSelectedElement(element);
      form.setFieldsValue({
        selector: element.selector,
        selector_type: element.selectorType,
      });
      setElementLibraryVisible(false);
      message.success(`已选择元素: ${element.name}`);
    }
  };

  // 显示元素库浮窗
  const elementLibraryContent = (
    <div style={{ width: 300, maxHeight: 400, overflow: 'auto' }}>
      <div style={{ marginBottom: 8, fontWeight: 'bold' }}>
        元素库 ({elementLibrary.length})
      </div>
      {elementLibrary.length === 0 ? (
        <div style={{ color: '#999', padding: 16, textAlign: 'center' }}>
          暂无元素，请先捕获元素
        </div>
      ) : (
        <List
          size="small"
          dataSource={elementLibrary}
          renderItem={item => (
            <List.Item
              style={{ cursor: 'pointer' }}
              onClick={() => handleSelectFromLibrary(item.id)}
            >
              <List.Item.Meta
                title={
                  <Space>
                    <Tag color="blue">{item.tagName}</Tag>
                    <span>{item.name}</span>
                  </Space>
                }
                description={
                  <Text type="secondary" style={{ fontSize: 12 }}>
                    {item.selector}
                  </Text>
                }
              />
            </List.Item>
          )}
        />
      )}
    </div>
  );

  // 调用后端API捕获元素
  const handleCaptureElement = async () => {
    setIsCapturing(true);
    
    try {
      message.loading({
        content: '正在启动浏览器，请稍候...',
        key: 'capture',
        duration: 0
      });
      
      // 调用后端元素捕获API
      const response = await fetch('http://localhost:8080/api/element/capture', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          url: form.getFieldValue('url') || 'https://www.baidu.com',
          timeout: 60
        }),
      });
      
      const result = await response.json();
      
      if (result.success && result.element) {
        const element = result.element;
        
        // 创建元素对象（符合ElementDefinition接口）
        const capturedElement: ElementDefinition = {
          id: `el_${Date.now()}`,
          name: `${element.tag}${element.id ? '_' + element.id : '_element'}`,
          selector: element.cssSelector || element.cssPath,
          selectorType: 'css',
          tagName: element.tag,
          description: element.text ? `文本: ${element.text.substring(0, 50)}` : '捕获的元素',
          attributes: element.attributes || {},
          domPath: element.cssPath ? element.cssPath.split(' > ') : [element.tag],
          capturedAt: Date.now(),
          pageId: webPageVar
        };
        
        // 保存到元素库
        addElement(capturedElement);
        
        // 设置为当前选择的元素
        setSelectedElement(capturedElement);
        form.setFieldsValue({
          selector: capturedElement.selector,
          selector_type: 'css',
        });
        
        message.success({
          content: `成功捕获元素: ${capturedElement.name}，已保存到元素库`,
          key: 'capture'
        });
        
        // 自动打开元素编辑器
        setElementEditorVisible(true);
      } else {
        message.error({
          content: result.error || '元素捕获失败或已取消',
          key: 'capture'
        });
      }
    } catch (error) {
      message.error({
        content: `捕获出错: ${error}`,
        key: 'capture'
      });
    } finally {
      setIsCapturing(false);
    }
  };

  // 运行当前指令
  const handleRunCurrent = () => {
    message.info('单步执行功能开发中...');
  };

  // 输入方式选项
  const inputMethods = [
    { value: 'simulate', label: '模拟人工输入', desc: '像人工敲字，兼容性最好' },
    { value: 'chromium', label: '谷歌系浏览器接口输入（稳定）', desc: '通过Chromium接口直接发送输入事件，速度快' },
    { value: 'clipboard', label: '剪贴板输入', desc: '保留格式与特殊字符，适合复杂内容' },
    { value: 'automation', label: '自动化接口输入', desc: '调用元素自身实现的自动化接口' },
  ];

  if (!step) return null;

  return (
    <Modal
      title={
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <EditOutlined style={{ fontSize: 20, color: '#1677ff' }} />
          <div>
            <div style={{ fontSize: 16, fontWeight: 500 }}>填写输入框(web)</div>
            <div style={{ fontSize: 12, color: '#8c8c8c' }}>
              在网页输入框中输入内容
            </div>
          </div>
        </div>
      }
      open={visible}
      onOk={handleOk}
      onCancel={onClose}
      width={700}
      destroyOnClose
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
            <Button type="primary" onClick={handleOk} style={{ backgroundColor: '#ff4d4f', borderColor: '#ff4d4f' }}>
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
            {/* 网页对象选择 */}
            <div style={{ marginBottom: 24 }}>
              <div style={{ 
                fontSize: 14, 
                fontWeight: 500, 
                color: '#262626',
                marginBottom: 16,
                paddingLeft: 8,
                borderLeft: '3px solid #1677ff'
              }}>
                指令输入
              </div>
              
              <Form.Item
                name="web_page"
                label="网页对象"
                rules={[{ required: true, message: '请选择网页对象' }]}
              >
                <Select placeholder="选择网页对象">
                  {pageObjects.length === 0 ? (
                    <Option value="web_page">web_page</Option>
                  ) : (
                    pageObjects.map(page => (
                      <Option key={page.id} value={page.id}>
                        {page.name} ({page.url})
                      </Option>
                    ))
                  )}
                </Select>
              </Form.Item>

              {/* 操作目标 - 元素捕获区域 */}
              <Form.Item
                label="操作目标"
                required
              >
                {selectedElement ? (
                  <div style={{
                    background: '#f6ffed',
                    border: '1px solid #b7eb8f',
                    borderRadius: 6,
                    padding: '12px 16px',
                  }}>
                    <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 8, flex: 1 }}>
                        <CheckCircleOutlined style={{ color: '#52c41a', fontSize: 16, marginTop: 2 }} />
                        <div style={{ flex: 1 }}>
                          <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 4 }}>
                            <Text strong style={{ fontSize: 14 }}>{selectedElement.name}</Text>
                            <Tag color="blue" style={{ fontSize: 11, padding: '0 4px', lineHeight: '16px' }}>{selectedElement.tagName}</Tag>
                          </div>
                          <div style={{ fontSize: 12, color: '#8c8c8c' }}>
                            选择器: {selectedElement.selector}
                          </div>
                          {selectedElement.description && (
                            <div style={{ fontSize: 12, color: '#bfbfbf', marginTop: 2 }}>
                              {selectedElement.description}
                            </div>
                          )}
                        </div>
                      </div>
                      <Space size={16}>
                        <Button 
                          type="link" 
                          size="small"
                          style={{ padding: 0, color: '#1677ff' }}
                          onClick={handleEditElement}
                        >
                          编辑
                        </Button>
                        <Button 
                          type="link" 
                          size="small"
                          style={{ padding: 0, color: '#ff4d4f' }}
                          onClick={() => setSelectedElement(null)}
                        >
                          重新选择
                        </Button>
                      </Space>
                    </div>
                  </div>
                ) : (
                  <div style={{
                    background: '#fafafa',
                    border: '1px dashed #d9d9d9',
                    borderRadius: 6,
                    padding: '20px',
                    textAlign: 'center'
                  }}>
                    <div style={{ color: '#8c8c8c', marginBottom: 12 }}>
                      <AimOutlined style={{ fontSize: 24, marginBottom: 8 }} />
                      <div>未选择元素</div>
                    </div>
                    <Space>
                      <Button 
                        type="primary" 
                        icon={<AimOutlined />}
                        onClick={handleCaptureElement}
                        loading={isCapturing}
                      >
                        {isCapturing ? '捕获中...' : '捕获新元素'}
                      </Button>
                      <Popover
                        content={elementLibraryContent}
                        title="选择元素"
                        trigger="click"
                        open={elementLibraryVisible}
                        onOpenChange={setElementLibraryVisible}
                      >
                        <Button icon={<DatabaseOutlined />}>
                          元素库 ({elementLibrary.length})
                        </Button>
                      </Popover>
                    </Space>
                  </div>
                )}
              </Form.Item>

              {/* 隐藏的选择器字段 */}
              <Form.Item name="selector" hidden>
                <Input />
              </Form.Item>
              <Form.Item name="selector_type" hidden>
                <Input />
              </Form.Item>

              {/* 输入内容 */}
              <Form.Item
                name="text"
                label={
                  <span>
                    输入内容
                    <Tooltip title="支持快捷键，如：{enter}代表回车键">
                      <QuestionCircleOutlined style={{ marginLeft: 4, color: '#bfbfbf' }} />
                    </Tooltip>
                  </span>
                }
                rules={[{ required: true, message: '请输入内容' }]}
              >
                <TextArea 
                  placeholder="请输入要输入的内容...&#10;支持快捷键：{enter}回车 {tab}制表符"
                  rows={3}
                />
              </Form.Item>

              {/* 追加输入选项 */}
              <Form.Item
                name="append"
                valuePropName="checked"
                style={{ marginBottom: 8 }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                  <Switch size="small" />
                  <span style={{ color: '#595959' }}>追加输入</span>
                  <Tooltip title="勾选后在现有内容后继续追加，否则先清空">
                    <QuestionCircleOutlined style={{ color: '#bfbfbf' }} />
                  </Tooltip>
                </div>
              </Form.Item>

              {/* 输入验证选项 */}
              <Form.Item
                name="enable_validation"
                valuePropName="checked"
                style={{ marginBottom: 8 }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                  <Switch size="small" />
                  <span style={{ color: '#595959' }}>启用输入验证</span>
                  <Tooltip title="勾选后会验证输入是否成功">
                    <QuestionCircleOutlined style={{ color: '#bfbfbf' }} />
                  </Tooltip>
                </div>
              </Form.Item>

              {/* 输入方式 */}
              <Form.Item
                name="input_method"
                label="输入方式"
              >
                <Radio.Group 
                  value={inputMethod}
                  onChange={(e) => setInputMethod(e.target.value)}
                >
                  <Space direction="vertical" style={{ width: '100%' }}>
                    {inputMethods.map(method => (
                      <Radio key={method.value} value={method.value}>
                        <div style={{ display: 'inline-block' }}>
                          <div>{method.label}</div>
                          <div style={{ fontSize: 12, color: '#8c8c8c' }}>{method.desc}</div>
                        </div>
                      </Radio>
                    ))}
                  </Space>
                </Radio.Group>
              </Form.Item>
            </div>

            {/* 高级选项 */}
            <div style={{ marginBottom: 24 }}>
              <div style={{ 
                fontSize: 14, 
                fontWeight: 500, 
                color: '#262626',
                marginBottom: 16,
                paddingLeft: 8,
                borderLeft: '3px solid #1677ff'
              }}>
                高级选项
              </div>
              
              <Form.Item
                name="click_before"
                valuePropName="checked"
                style={{ marginBottom: 8 }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                  <Switch size="small" defaultChecked />
                  <span style={{ color: '#595959' }}>输入前点击元素</span>
                  <Tooltip title="输入前先点击元素获取焦点">
                    <QuestionCircleOutlined style={{ color: '#bfbfbf' }} />
                  </Tooltip>
                </div>
              </Form.Item>

              <Form.Item
                name="press_enter"
                valuePropName="checked"
                style={{ marginBottom: 8 }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                  <Switch size="small" />
                  <span style={{ color: '#595959' }}>输入后按回车</span>
                </div>
              </Form.Item>

              <Form.Item
                name="key_interval"
                label={
                  <span>
                    按键输入间隔(ms)
                    <Tooltip title="两次按键之间的间隔时间，输入出错时可适当延长">
                      <QuestionCircleOutlined style={{ marginLeft: 4, color: '#bfbfbf' }} />
                    </Tooltip>
                  </span>
                }
              >
                <InputNumber min={0} max={1000} style={{ width: 120 }} />
              </Form.Item>

              <Form.Item
                name="wait_timeout"
                label="等待元素存在(s)"
              >
                <InputNumber min={1} max={60} style={{ width: 120 }} />
              </Form.Item>
            </div>

            {/* 备注说明 */}
            <div>
              <div style={{ 
                fontSize: 14, 
                fontWeight: 500, 
                color: '#262626',
                marginBottom: 16,
                paddingLeft: 8,
                borderLeft: '3px solid #1677ff'
              }}>
                备注说明
              </div>
              <Form.Item name="description">
                <TextArea 
                  placeholder="添加备注说明..." 
                  rows={2}
                />
              </Form.Item>
            </div>
          </Form>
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
              label="执行后等待(秒)"
              tooltip="在执行此指令后等待的时间"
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
              <Radio.Group defaultValue="stop">
                <Space direction="vertical">
                  <Radio value="stop">停止流程</Radio>
                  <Radio value="continue">继续执行</Radio>
                  <Radio value="retry">重试</Radio>
                </Space>
              </Radio.Group>
            </Form.Item>
            <Form.Item label="执行错误时截图">
              <Switch defaultChecked={true} />
            </Form.Item>
          </Form>
        </TabPane>
      </Tabs>

      {/* 元素编辑器 */}
      <ElementEditor
        visible={elementEditorVisible}
        element={selectedElement}
        onClose={() => setElementEditorVisible(false)}
        onSave={handleSaveElement}
        onRecapture={handleCaptureElement}
      />
    </Modal>
  );
}
