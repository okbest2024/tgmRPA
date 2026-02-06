import React, { useState, useEffect, useRef } from 'react';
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
  Card,
  Badge,
  Radio,
  Alert,
  Descriptions,
} from 'antd';

const { TabPane } = Tabs;
const { Option } = Select;
const { TextArea } = Input;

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
  BulbOutlined,
  NodeIndexOutlined,
  ToolOutlined,
  PlayCircleOutlined,
  PauseCircleOutlined,
  AppstoreAddOutlined,
  FileSearchOutlined,
  InfoCircleOutlined,
  ThunderboltOutlined,
  SafetyOutlined,
  RobotOutlined,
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
  onHighlight?: (element: ElementDefinition) => Promise<boolean>;
}

// 选择器类型选项
const selectorTypeOptions = [
  { value: 'default', label: '智能选择器', desc: '系统自动选择最稳定的属性组合' },
  { value: 'automationId', label: 'Automation ID', desc: '通过自动化ID定位（最稳定）' },
  { value: 'name', label: '名称定位', desc: '通过元素名称/文本定位' },
  { value: 'xpath', label: 'XPath', desc: '通过XPath表达式定位' },
  { value: 'cv', label: '图像匹配', desc: '通过图像相似度定位' },
];

/**
 * 影刀风格元素编辑器 - 增强版
 * 
 * 功能特点：
 * 1. 预览截图带红色高亮框
 * 2. 智能选择器策略
 * 3. 元素层级路径编辑
 * 4. 多种定位方式选择
 * 5. 一键校验和高亮
 * 6. AI智能修复
 */
export default function ElementEditorYingdao({
  visible,
  element,
  screenshot,
  onClose,
  onSave,
  onRecapture,
  onValidate,
  onRepair,
  onHighlight,
}: ElementEditorProps) {
  const [form] = Form.useForm();
  const [activeTab, setActiveTab] = useState('preview');
  const [validating, setValidating] = useState(false);
  const [repairing, setRepairing] = useState(false);
  const [highlighting, setHighlighting] = useState(false);
  const [validationResult, setValidationResult] = useState<{
    success: boolean;
    message: string;
    found?: boolean;
    highlighted?: boolean;
  } | null>(null);
  const [imageLoaded, setImageLoaded] = useState(false);
  const [selectedAttrs, setSelectedAttrs] = useState<string[]>([]);
  const [selectorMode, setSelectorMode] = useState<'default' | 'automationId' | 'name' | 'xpath' | 'cv'>('default');
  const [xpathExpression, setXpathExpression] = useState('');
  
  // AI优化相关状态
  const [aiOptimizing, setAiOptimizing] = useState(false);
  const [aiLocatorSuggestions, setAiLocatorSuggestions] = useState<any[]>([]);
  const [stabilityReport, setStabilityReport] = useState<any>(null);
  const [anchorAnalysis, setAnchorAnalysis] = useState<any>(null);

  // 初始化
  useEffect(() => {
    if (visible && element) {
      form.setFieldsValue({
        name: element.name,
        selectorType: element.selectorType || 'default',
        xpath: element.selector || '',
      });
      
      setValidationResult(null);
      setImageLoaded(false);
      setSelectorMode((element.selectorType as any) || 'default');
      setXpathExpression(element.selector || '');
      
      // 默认选中所有属性
      const attrKeys = Object.keys(element.attributes || {});
      setSelectedAttrs(attrKeys);
      
      // 重置AI优化状态
      setAiLocatorSuggestions([]);
      setStabilityReport(null);
      setAnchorAnalysis(null);
      
      // 自动进行AI分析
      if (element) {
        analyzeElementWithAI(element);
      }
    }
  }, [visible, element, form]);
  
  // AI分析元素
  const analyzeElementWithAI = async (elem: ElementDefinition) => {
    try {
      // 1. 评估稳定性
      const stabilityResponse = await fetch('http://127.0.0.1:8080/api/element/ai/stability', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
          element: {
            control_type: elem.tagName,
            automation_id: elem.attributes?.automationId,
            name: elem.name,
            class_name: elem.attributes?.className,
            path_depth: elem.attributes?.path?.split('/').length || 0,
            sibling_count: elem.attributes?.siblingCount || 0,
          }
        }),
      });
      
      if (stabilityResponse.ok) {
        const stabilityData = await stabilityResponse.json();
        if (stabilityData.success) {
          setStabilityReport(stabilityData.report);
        }
      }
      
      // 2. 分析是否需要锚点
      const anchorResponse = await fetch('http://127.0.0.1:8080/api/element/ai/anchor/analyze', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
          element: {
            control_type: elem.tagName,
            automation_id: elem.attributes?.automationId,
            name: elem.name,
            class_name: elem.attributes?.className,
            path_depth: elem.attributes?.path?.split('/').length || 0,
            sibling_count: elem.attributes?.siblingCount || 0,
          }
        }),
      });
      
      if (anchorResponse.ok) {
        const anchorData = await anchorResponse.json();
        if (anchorData.success) {
          setAnchorAnalysis(anchorData);
        }
      }
      
    } catch (error) {
      console.error('AI分析失败:', error);
    }
  };
  
  // AI优化定位器
  const handleAIOptimize = async () => {
    if (!element) return;
    
    setAiOptimizing(true);
    message.loading({ content: 'AI正在分析并生成最优定位器...', duration: 0 });
    
    try {
      const response = await fetch('http://127.0.0.1:8080/api/element/ai/locators', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
          element: {
            control_type: element.tagName,
            automation_id: element.attributes?.automationId,
            name: element.name,
            class_name: element.attributes?.className,
            path_depth: element.attributes?.path?.split('/').length || 0,
            sibling_count: element.attributes?.siblingCount || 0,
            screenshot: element.attributes?.screenshot,
          }
        }),
      });
      
      const data = await response.json();
      message.destroy();
      
      if (data.success) {
        setAiLocatorSuggestions(data.locators || []);
        message.success(`AI已生成 ${data.locators?.length || 0} 个定位器建议`);
        
        // 如果有推荐的最佳定位器，自动应用
        if (data.recommended) {
          setSelectorMode(data.recommended.type as any);
          message.success(`已自动选择最优定位器: ${data.recommended.strategy}`);
        }
      } else {
        message.error(data.error || 'AI优化失败');
      }
    } catch (error) {
      message.destroy();
      message.error('AI优化请求失败');
      console.error(error);
    } finally {
      setAiOptimizing(false);
    }
  };

  // 校验元素
  const handleValidate = async () => {
    if (!element || !onValidate) {
      message.info('暂不支持校验此类型元素');
      return;
    }

    setValidating(true);
    setValidationResult(null);
    message.loading({ content: '正在屏幕上高亮显示元素，请查看红框标记...', duration: 0 });

    try {
      const success = await onValidate(element);
      message.destroy();
      
      setValidationResult({
        success,
        message: success ? '✅ 校验通过' : '❌ 校验失败',
        found: success,
      });

      if (success) {
        message.success('元素校验通过！已在屏幕上用红框标记位置');
      } else {
        message.warning('元素校验失败，建议重新捕获或修复');
      }
    } catch (error) {
      message.destroy();
      setValidationResult({
        success: false,
        message: '校验过程出错',
      });
      message.error('校验失败');
    } finally {
      setValidating(false);
    }
  };

  // AI修复元素
  const handleRepair = async () => {
    if (!element || !onRepair) {
      message.info('暂不支持自动修复');
      return;
    }

    setRepairing(true);
    message.loading({ content: 'AI正在分析并修复元素...', duration: 0 });

    try {
      const repaired = await onRepair(element);
      message.destroy();
      
      if (repaired) {
        message.success('元素修复成功！已生成更稳定的属性');
        // 更新表单
        form.setFieldsValue({
          name: repaired.name,
        });
      } else {
        message.error('修复失败，请手动编辑或重新捕获');
      }
    } catch (error) {
      message.destroy();
      message.error('修复过程出错');
    } finally {
      setRepairing(false);
    }
  };

  // 屏幕高亮
  const handleHighlight = async () => {
    if (!element || !onHighlight) {
      message.info('暂不支持屏幕高亮');
      return;
    }

    setHighlighting(true);
    message.loading({ content: '正在屏幕上高亮显示元素...', duration: 0 });

    try {
      const success = await onHighlight(element);
      message.destroy();
      
      if (success) {
        message.success('已在屏幕上用红框标记元素位置（闪烁3次）');
      } else {
        message.warning('未能高亮显示元素');
      }
    } catch (error) {
      message.destroy();
      message.error('高亮失败');
    } finally {
      setHighlighting(false);
    }
  };

  // 保存元素
  const handleSave = () => {
    form.validateFields().then((values) => {
      if (element) {
        // 根据选择器模式构建最终选择器
        let finalSelector = element.selector;
        if (selectorMode === 'xpath') {
          finalSelector = xpathExpression;
        }

        const updatedElement: ElementDefinition = {
          ...element,
          name: values.name,
          selector: finalSelector,
          selectorType: selectorMode,
          // 只保留选中的属性
          attributes: selectedAttrs.reduce((acc, key) => {
            if (element.attributes?.[key] !== undefined) {
              acc[key] = element.attributes[key];
            }
            return acc;
          }, {} as Record<string, any>),
        };
        
        onSave(updatedElement);
        message.success('元素已保存');
        onClose();
      }
    });
  };

  // 渲染截图预览（影刀风格）
  const renderScreenshot = () => {
    const imageSrc = screenshot || element?.attributes?.screenshot;
    const hasHighlight = element?.boundingRectangle;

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

          {/* 红色高亮框 */}
          {hasHighlight && (
            <div
              style={{
                position: 'absolute',
                left: '50px',
                top: '50px',
                width: `${element.boundingRectangle?.width || 0}px`,
                height: `${element.boundingRectangle?.height || 0}px`,
                border: '3px solid #ff4d4f',
                borderRadius: 2,
                backgroundColor: 'rgba(255, 77, 79, 0.1)',
                pointerEvents: 'none',
                animation: 'pulse 1.5s ease-in-out infinite',
              }}
            >
              {/* 角标 */}
              <div style={{
                position: 'absolute',
                top: -8,
                left: -8,
                width: 16,
                height: 16,
                background: '#ff4d4f',
                borderRadius: '50%',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                color: 'white',
                fontSize: 10,
                fontWeight: 'bold',
              }}>
                1
              </div>
            </div>
          )}
          
          <style>{`
            @keyframes pulse {
              0%, 100% { opacity: 1; }
              50% { opacity: 0.6; }
            }
          `}</style>
        </div>
      </div>
    );
  };

  // 渲染属性选择（影刀风格 - 智能选择器）
  const renderAttributeSelector = () => {
    if (!element?.attributes) return null;

    const treeData = Object.entries(element.attributes).map(([key, value], index) => ({
      title: (
        <Checkbox 
          checked={selectedAttrs.includes(key)}
          onChange={(e) => {
            if (e.target.checked) {
              setSelectedAttrs([...selectedAttrs, key]);
            } else {
              setSelectedAttrs(selectedAttrs.filter(k => k !== key));
            }
          }}
        >
          <span style={{ fontFamily: 'monospace' }}>
            <Tag color="blue">{key}</Tag>
            <span style={{ color: '#666', marginLeft: 8 }}>{String(value).substring(0, 50)}</span>
          </span>
        </Checkbox>
      ),
      key: key,
      selectable: false,
    }));

    return (
      <div style={{ maxHeight: 200, overflow: 'auto', border: '1px solid #d9d9d9', borderRadius: 4, padding: 8 }}>
        <div style={{ marginBottom: 8, color: '#666', fontSize: 12 }}>
          <InfoCircleOutlined style={{ marginRight: 4 }} />
          勾选用于定位元素的属性（建议保留 id、name、class 等稳定属性）
        </div>
        {treeData.map(item => (
          <div key={item.key} style={{ padding: '4px 0' }}>{item.title}</div>
        ))}
      </div>
    );
  };

  // 渲染选择器配置
  const renderSelectorConfig = () => {
    return (
      <div>
        <Alert
          message="选择器配置"
          description="选择最适合的元素定位方式，提高自动化稳定性"
          type="info"
          showIcon
          style={{ marginBottom: 16 }}
        />
        
        <Radio.Group 
          value={selectorMode} 
          onChange={(e) => setSelectorMode(e.target.value)}
          style={{ marginBottom: 16 }}
        >
          <Space direction="vertical">
            {selectorTypeOptions.map(opt => (
              <Radio.Button 
                key={opt.value} 
                value={opt.value}
                style={{ width: '100%', textAlign: 'left', height: 'auto', padding: '8px 16px' }}
              >
                <div>
                  <div style={{ fontWeight: 500 }}>{opt.label}</div>
                  <div style={{ fontSize: 12, color: '#8c8c8c' }}>{opt.desc}</div>
                </div>
              </Radio.Button>
            ))}
          </Space>
        </Radio.Group>

        {selectorMode === 'default' && (
          <>
            <Divider />
            <div style={{ marginBottom: 8, fontWeight: 500 }}>
              <BulbOutlined style={{ marginRight: 4 }} />
              智能选择器属性
            </div>
            {renderAttributeSelector()}
          </>
        )}

        {selectorMode === 'xpath' && (
          <>
            <Divider />
            <div style={{ marginBottom: 8, fontWeight: 500 }}>
              <NodeIndexOutlined style={{ marginRight: 4 }} />
              XPath 表达式
            </div>
            <TextArea
              value={xpathExpression}
              onChange={(e) => setXpathExpression(e.target.value)}
              rows={3}
              placeholder="例如: //Button[@Name='播放']"
            />
            <div style={{ marginTop: 8, color: '#666', fontSize: 12 }}>
              常用语法：
              <ul style={{ margin: '4px 0', paddingLeft: 16 }}>
                <li>//Button - 按控件类型查找</li>
                <li>//Button[@Name='播放'] - 按名称查找</li>
                <li>//Button[contains(@Name,'播放')] - 模糊匹配</li>
              </ul>
            </div>
          </>
        )}
      </div>
    );
  };

  // 渲染元素信息
  const renderElementInfo = () => {
    if (!element) return null;

    const attrs = element.attributes || {};
    
    return (
      <Descriptions column={2} size="small" bordered>
        <Descriptions.Item label="控件类型" span={1}>
          <Tag color="blue">{attrs.controlType || element.tagName}</Tag>
        </Descriptions.Item>
        <Descriptions.Item label="进程名" span={1}>
          {attrs.processName || '-'}
        </Descriptions.Item>
        <Descriptions.Item label="窗口标题" span={2}>
          {attrs.windowTitle || '-'}
        </Descriptions.Item>
        <Descriptions.Item label="AutomationId" span={2}>
          <code>{attrs.automationId || '-'}</code>
        </Descriptions.Item>
        <Descriptions.Item label="ClassName" span={2}>
          <code>{attrs.className || '-'}</code>
        </Descriptions.Item>
        {element.boundingRectangle && (
          <>
            <Descriptions.Item label="位置" span={1}>
              {element.boundingRectangle.left}, {element.boundingRectangle.top}
            </Descriptions.Item>
            <Descriptions.Item label="大小" span={1}>
              {element.boundingRectangle.width} × {element.boundingRectangle.height}
            </Descriptions.Item>
          </>
        )}
      </Descriptions>
    );
  };

  // 渲染AI优化
  const renderAIOptimization = () => {
    return (
      <div>
        <Alert
          message="AI智能优化"
          description="使用AI分析元素特征，生成最稳定的定位策略"
          type="info"
          showIcon
          style={{ marginBottom: 16 }}
        />
        
        {/* 稳定性评估 */}
        {stabilityReport && (
          <Card 
            size="small" 
            title={
              <span>
                <SafetyOutlined style={{ color: '#52c41a', marginRight: 8 }} />
                稳定性评估
              </span>
            }
            style={{ marginBottom: 16 }}
          >
            <div style={{ display: 'flex', alignItems: 'center', marginBottom: 12 }}>
              <div style={{ flex: 1 }}>
                <div style={{ fontSize: 24, fontWeight: 'bold', color: 
                  stabilityReport.overall_score >= 0.8 ? '#52c41a' : 
                  stabilityReport.overall_score >= 0.6 ? '#faad14' : '#ff4d4f'
                }}>
                  {Math.round(stabilityReport.overall_score * 100)}%
                </div>
                <div style={{ color: '#8c8c8c' }}>{stabilityReport.level_text}</div>
              </div>
              <div style={{ flex: 2 }}>
                {stabilityReport.recommendations?.map((rec: string, idx: number) => (
                  <div key={idx} style={{ fontSize: 12, color: '#666', marginBottom: 4 }}>
                    {rec}
                  </div>
                ))}
              </div>
            </div>
          </Card>
        )}
        
        {/* 锚点建议 */}
        {anchorAnalysis?.needs_anchor && (
          <Card 
            size="small" 
            title={
              <span>
                <AimOutlined style={{ color: '#faad14', marginRight: 8 }} />
                锚点定位建议
              </span>
            }
            style={{ marginBottom: 16 }}
          >
            <Alert
              message={anchorAnalysis.suggestion}
              type="warning"
              showIcon
              action={
                <Button size="small" type="primary">
                  启用锚点定位
                </Button>
              }
            />
            {anchorAnalysis.reasons?.map((reason: string, idx: number) => (
              <div key={idx} style={{ fontSize: 12, color: '#666', marginTop: 8 }}>
                • {reason}
              </div>
            ))}
          </Card>
        )}
        
        {/* AI定位器建议 */}
        <Card 
          size="small" 
          title={
            <span>
              <ThunderboltOutlined style={{ color: '#722ed1', marginRight: 8 }} />
              AI定位器建议
            </span>
          }
          extra={
            <Button 
              type="primary" 
              icon={<RobotOutlined />}
              onClick={handleAIOptimize}
              loading={aiOptimizing}
              size="small"
            >
              生成建议
            </Button>
          }
          style={{ marginBottom: 16 }}
        >
          {aiLocatorSuggestions.length > 0 ? (
            <div>
              {aiLocatorSuggestions.map((locator: any) => (
                <div 
                  key={locator.id}
                  style={{ 
                    padding: 12, 
                    marginBottom: 8, 
                    border: '1px solid #d9d9d9',
                    borderRadius: 4,
                    background: locator.rank === 1 ? '#f6ffed' : '#fafafa',
                    borderColor: locator.rank === 1 ? '#52c41a' : '#d9d9d9',
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <div>
                      <Tag color={locator.rank === 1 ? 'success' : 'default'}>
                        #{locator.rank}
                      </Tag>
                      <span style={{ fontWeight: 500 }}>{locator.strategy}</span>
                    </div>
                    <div style={{ textAlign: 'right' }}>
                      <div style={{ fontSize: 12, color: '#8c8c8c' }}>
                        稳定性: {Math.round(locator.stability_score * 100)}%
                      </div>
                    </div>
                  </div>
                  <div style={{ marginTop: 8, fontSize: 12 }}>
                    <code style={{ background: '#f5f5f5', padding: '2px 6px', borderRadius: 3 }}>
                      {locator.value}
                    </code>
                  </div>
                  <div style={{ marginTop: 4, fontSize: 11, color: '#8c8c8c' }}>
                    {locator.recommendation}
                  </div>
                  {locator.rank === 1 && (
                    <div style={{ marginTop: 8 }}>
                      <Tag color="success">推荐使用</Tag>
                    </div>
                  )}
                </div>
              ))}
            </div>
          ) : (
            <Empty 
              image={Empty.PRESENTED_IMAGE_SIMPLE}
              description="点击'生成建议'按钮获取AI定位器建议"
            />
          )}
        </Card>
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
      width={850}
      destroyOnClose
      footer={null}
      zIndex={9999}
      style={{ top: 20 }}
      maskStyle={{ zIndex: 9998 }}
    >
      {/* 头部 */}
      <div style={{ 
        padding: '16px 24px', 
        borderBottom: '1px solid #e8e8e8',
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        background: '#fafafa',
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <div style={{
            width: 40,
            height: 40,
            borderRadius: 8,
            background: 'linear-gradient(135deg, #722ed1 0%, #b37feb 100%)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}>
            <AimOutlined style={{ fontSize: 20, color: '#fff' }} />
          </div>
          <div>
            <div style={{ fontSize: 16, fontWeight: 600 }}>元素编辑器</div>
            <div style={{ fontSize: 12, color: '#8c8c8c' }}>
              {element.elementType === 'desktop' ? '桌面元素' : '网页元素'} · {element.tagName}
            </div>
          </div>
        </div>
        
        <Space>
          <Tooltip title="在屏幕上高亮显示元素位置">
            <Button 
              icon={<PlayCircleOutlined />}
              onClick={handleHighlight}
              loading={highlighting}
            >
              屏幕高亮
            </Button>
          </Tooltip>
          
          {onRepair && (
            <Button 
              icon={<ToolOutlined />}
              onClick={handleRepair}
              loading={repairing}
            >
              AI修复
            </Button>
          )}
          
          <Button 
            icon={<ReloadOutlined />}
            onClick={() => onRecapture('normal')}
          >
            重新捕获
          </Button>
        </Space>
      </div>

      {/* 元素名称输入 */}
      <div style={{ padding: '16px 24px', borderBottom: '1px solid #e8e8e8' }}>
        <Form form={form} layout="vertical">
          <Form.Item
            label="元素名称"
            name="name"
            rules={[{ required: true, message: '请输入元素名称' }]}
          >
            <Input 
              placeholder="例如：播放按钮、登录输入框" 
              size="large"
              prefix={<EditOutlined style={{ color: '#722ed1' }} />}
              suffix={
                validationResult?.success ? (
                  <CheckCircleOutlined style={{ color: '#52c41a' }} />
                ) : validationResult && !validationResult.success ? (
                  <CloseOutlined style={{ color: '#ff4d4f' }} />
                ) : null
              }
            />
          </Form.Item>
        </Form>
      </div>

      {/* 标签页 */}
      <Tabs 
        activeKey={activeTab} 
        onChange={setActiveTab}
        type="card"
        style={{ margin: '16px 24px' }}
        tabBarExtraContent={
          <Button
            type="primary"
            ghost
            icon={validationResult?.success ? <CheckOutlined /> : <CheckCircleOutlined />}
            onClick={handleValidate}
            loading={validating}
            disabled={!onValidate}
            style={{ 
              color: validationResult?.success ? '#52c41a' : '#722ed1',
              borderColor: validationResult?.success ? '#52c41a' : '#722ed1',
            }}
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
          <div style={{ padding: '8px 0' }}>
            {renderScreenshot()}
            
            {validationResult && (
              <Alert
                style={{ marginTop: 16 }}
                message={validationResult.message}
                type={validationResult.success ? 'success' : 'error'}
                showIcon
                action={
                  !validationResult.success && onRepair && (
                    <Button size="small" danger onClick={handleRepair} loading={repairing}>
                      尝试修复
                    </Button>
                  )
                }
              />
            )}
          </div>
        </TabPane>

        <TabPane 
          tab={
            <span>
              <FileSearchOutlined /> 元素信息
            </span>
          } 
          key="info"
        >
          <div style={{ padding: '8px 0' }}>
            {renderElementInfo()}
          </div>
        </TabPane>

        <TabPane 
          tab={
            <span>
              <NodeIndexOutlined /> 选择器
            </span>
          } 
          key="selector"
        >
          <div style={{ padding: '8px 0' }}>
            {renderSelectorConfig()}
          </div>
        </TabPane>

        <TabPane 
          tab={
            <span>
              <RobotOutlined /> AI优化
            </span>
          } 
          key="ai"
        >
          <div style={{ padding: '8px 0' }}>
            {renderAIOptimization()}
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
        background: '#fafafa',
      }}>
        <Button icon={<InfoCircleOutlined />}>帮助</Button>
        <Space>
          <Button onClick={onClose}>取消</Button>
          <Button 
            type="primary" 
            size="large"
            onClick={handleSave}
            style={{ 
              backgroundColor: '#ff4d4f', 
              borderColor: '#ff4d4f',
              paddingLeft: 32,
              paddingRight: 32,
            }}
          >
            完成
          </Button>
        </Space>
      </div>
    </Modal>
  );
}
