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
  Divider,
  Typography,
  Card,
  Tag,
} from 'antd';
import {
  QuestionCircleOutlined,
  PlayCircleOutlined,
  GlobalOutlined,
  LinkOutlined,
  FileTextOutlined,
  EditOutlined,
  AimOutlined,
  CheckCircleOutlined,
} from '@ant-design/icons';
import { useRPAStore, FlowStep } from '../store/rpaStore';
import WebTypeConfig from './WebTypeConfig';
import DesktopClickConfig from './DesktopClickConfig';
import DesktopHoverConfig from './DesktopHoverConfig';

const { TabPane } = Tabs;
const { TextArea } = Input;
const { Option } = Select;
const { Text } = Typography;

// 指令参数定义 - 参考影刀设计
const commandParams: Record<string, any[]> = {
  'web.open': [
    {
      section: '指令输入',
      fields: [
        {
          name: 'browser',
          label: '浏览器类型',
          type: 'select',
          required: true,
          options: [
            { label: '影刀浏览器', value: 'yingdao' },
            { label: 'Chrome', value: 'chrome' },
            { label: 'Edge', value: 'edge' },
            { label: 'Firefox', value: 'firefox' },
          ],
          defaultValue: 'yingdao',
          description: '选择要使用的浏览器类型',
          icon: <GlobalOutlined />
        },
        {
          name: 'url',
          label: '网址',
          type: 'string',
          required: true,
          description: '要打开的网页地址，以http://或https://开头',
          placeholder: 'https://www.baidu.com',
          icon: <LinkOutlined />
        },
      ]
    },
    {
      section: '指令输出',
      fields: [
        {
          name: 'output_variable',
          label: '保存网页对象至',
          type: 'string',
          defaultValue: 'web_page',
          description: '将打开的网页对象保存到变量，供后续指令使用',
          placeholder: 'web_page'
        },
      ]
    },
  ],
  'web.click': [
    {
      section: '指令输入',
      fields: [
        {
          name: 'selector',
          label: '元素选择器',
          type: 'string',
          required: true,
          description: 'CSS选择器或XPath，用于定位要点击的元素',
          placeholder: '#submit-btn 或 //button[@id="submit"]'
        },
        {
          name: 'wait_time',
          label: '点击后等待(秒)',
          type: 'number',
          defaultValue: 0,
          description: '点击后等待的时间，用于页面跳转或加载'
        },
      ]
    },
  ],
  'web.type': [
    {
      section: '指令输入',
      fields: [
        {
          name: 'selector',
          label: '元素选择器',
          type: 'string',
          required: true,
          description: '输入框元素的CSS选择器或XPath',
          placeholder: '#username 或 //input[@name="username"]'
        },
        {
          name: 'text',
          label: '输入内容',
          type: 'textarea',
          required: true,
          description: '要输入的文本内容',
          placeholder: '请输入文本内容...'
        },
        {
          name: 'clear_first',
          label: '先清空内容',
          type: 'boolean',
          defaultValue: true,
          description: '输入前是否先清空原有内容'
        },
        {
          name: 'press_enter',
          label: '输入后按回车',
          type: 'boolean',
          defaultValue: false,
          description: '输入完成后是否模拟按回车键'
        },
      ]
    },
  ],
  'web.getText': [
    {
      section: '指令输入',
      fields: [
        {
          name: 'selector',
          label: '元素选择器',
          type: 'string',
          required: true,
          description: '要获取文本的元素选择器'
        },
      ]
    },
    {
      section: '指令输出',
      fields: [
        {
          name: 'variable',
          label: '保存至变量',
          type: 'string',
          required: true,
          description: '将获取的文本保存到指定变量名',
          placeholder: 'text_result'
        },
      ]
    },
  ],
  // ========== 桌面软件自动化指令 ==========
  'desktop.launch': [
    {
      section: '指令输入',
      fields: [
        {
          name: 'app_path',
          label: '应用路径',
          type: 'string',
          required: true,
          description: '要启动的应用程序完整路径，或系统命令如 notepad, calc',
          placeholder: 'C:\\Program Files\\app.exe 或 notepad'
        },
        {
          name: 'arguments',
          label: '启动参数',
          type: 'string',
          description: '传递给应用程序的参数（可选）',
          placeholder: '例如：/max, -debug'
        },
        {
          name: 'wait_time',
          label: '等待时间(秒)',
          type: 'number',
          defaultValue: 3,
          description: '等待应用启动完成的时间'
        },
      ]
    },
    {
      section: '指令输出',
      fields: [
        {
          name: 'output_window',
          label: '保存窗口对象至',
          type: 'string',
          defaultValue: 'window_obj',
          description: '将启动的应用窗口对象保存到变量，供后续指令使用',
          placeholder: 'window_obj'
        },
      ]
    },
  ],
  'desktop.close': [
    {
      section: '指令输入',
      fields: [
        {
          name: 'window_title',
          label: '窗口标题',
          type: 'string',
          description: '要关闭的窗口标题（支持模糊匹配）',
          placeholder: '无标题 - 记事本'
        },
        {
          name: 'process_name',
          label: '进程名称',
          type: 'string',
          description: '要关闭的进程名称',
          placeholder: 'notepad.exe'
        },
        {
          name: 'force_kill',
          label: '强制关闭',
          type: 'boolean',
          defaultValue: false,
          description: '是否强制结束进程'
        },
      ]
    },
  ],
  'desktop.attach': [
    {
      section: '指令输入',
      fields: [
        {
          name: 'window_title',
          label: '窗口标题',
          type: 'string',
          required: true,
          description: '要绑定的窗口标题（支持模糊匹配、正则表达式）',
          placeholder: '无标题 - 记事本 或 .*记事本.*'
        },
        {
          name: 'match_mode',
          label: '匹配模式',
          type: 'select',
          options: [
            { label: '包含', value: 'contains' },
            { label: '相等', value: 'equals' },
            { label: '正则匹配', value: 'regex' },
            { label: '开头匹配', value: 'startswith' },
          ],
          defaultValue: 'contains',
          description: '窗口标题匹配方式'
        },
        {
          name: 'wait_time',
          label: '等待时间(秒)',
          type: 'number',
          defaultValue: 5,
          description: '等待窗口出现的时间'
        },
      ]
    },
    {
      section: '指令输出',
      fields: [
        {
          name: 'output_window',
          label: '保存窗口对象至',
          type: 'string',
          defaultValue: 'window_obj',
          description: '将绑定的窗口对象保存到变量，供后续指令使用',
          placeholder: 'window_obj'
        },
      ]
    },
  ],
  'desktop.click': [
    {
      section: '指令输入',
      fields: [
        {
          name: 'window_obj',
          label: '窗口对象',
          type: 'select',
          required: true,
          options: [
            { label: '根据操作目标自动匹配', value: 'auto' },
          ],
          defaultValue: 'auto',
          description: '指定要操作的窗口，选择已获取的窗口对象或自动匹配'
        },
        {
          name: 'element',
          label: '操作目标',
          type: 'element',
          required: true,
          description: '从元素库选择已捕获的元素，或捕获新元素'
        },
        {
          name: 'simulate_human',
          label: '模拟人工点击',
          type: 'boolean',
          defaultValue: true,
          description: '勾选后，鼠标会模拟人工点击轨迹；如元素被遮挡，可取消勾选直接触发点击事件'
        },
        {
          name: 'show_mouse_track',
          label: '显示鼠标移动轨迹',
          type: 'boolean',
          defaultValue: false,
          description: '勾选显示完整鼠标移动轨迹，取消勾选直接显示最终结果'
        },
        {
          name: 'click_method',
          label: '点击方式',
          type: 'select',
          options: [
            { label: '单击', value: 'single' },
            { label: '双击', value: 'double' },
          ],
          defaultValue: 'single',
          description: '选择单击或双击'
        },
        {
          name: 'mouse_button',
          label: '鼠标按钮',
          type: 'select',
          options: [
            { label: '左键', value: 'left' },
            { label: '右键', value: 'right' },
            { label: '中键', value: 'middle' },
          ],
          defaultValue: 'left',
          description: '选择鼠标按钮'
        },
        {
          name: 'modifier_key',
          label: '辅助按键',
          type: 'select',
          options: [
            { label: '无', value: 'none' },
            { label: 'Alt', value: 'alt' },
            { label: 'Ctrl', value: 'ctrl' },
            { label: 'Shift', value: 'shift' },
            { label: 'Win', value: 'win' },
          ],
          defaultValue: 'none',
          description: '按住辅助按键进行点击'
        },
        {
          name: 'click_position',
          label: '鼠标点击位置',
          type: 'select',
          options: [
            { label: '中心点', value: 'center' },
            { label: '随机位置', value: 'random' },
            { label: '自定义', value: 'custom' },
          ],
          defaultValue: 'center',
          description: '选择点击位置'
        },
        {
          name: 'wait_timeout',
          label: '等待元素存在(秒)',
          type: 'number',
          defaultValue: 10,
          min: 0,
          max: 300,
          description: '等待目标元素出现的超时时间'
        },
        {
          name: 'delay_after',
          label: '执行后延迟(秒)',
          type: 'number',
          defaultValue: 0,
          min: 0,
          max: 60,
          description: '指令执行完成后等待的时间'
        },
      ]
    },
  ],
  'desktop.doubleClick': [
    {
      section: '指令输入',
      fields: [
        {
          name: 'window_obj',
          label: '窗口对象',
          type: 'string',
          description: '之前绑定的窗口对象变量名（可选）',
          placeholder: 'window_obj'
        },
        {
          name: 'element_name',
          label: '元素名称',
          type: 'string',
          required: true,
          description: '要双击的UI元素名称',
          placeholder: '文件图标'
        },
        {
          name: 'wait_time',
          label: '点击后等待(秒)',
          type: 'number',
          defaultValue: 0.5,
          description: '双击后等待的时间'
        },
      ]
    },
  ],
  'desktop.rightClick': [
    {
      section: '指令输入',
      fields: [
        {
          name: 'window_obj',
          label: '窗口对象',
          type: 'string',
          description: '之前绑定的窗口对象变量名（可选）',
          placeholder: 'window_obj'
        },
        {
          name: 'element_name',
          label: '元素名称',
          type: 'string',
          required: true,
          description: '要右键点击的UI元素名称',
          placeholder: '列表项'
        },
        {
          name: 'wait_time',
          label: '点击后等待(秒)',
          type: 'number',
          defaultValue: 0.5,
          description: '右键点击后等待的时间'
        },
      ]
    },
  ],
  'desktop.hover': [
    {
      section: '指令输入',
      fields: [
        {
          name: 'window_obj',
          label: '窗口对象',
          type: 'select',
          required: true,
          options: [
            { label: '根据操作目标自动匹配', value: 'auto' },
          ],
          defaultValue: 'auto',
          description: '指定要操作的窗口，选择已获取的窗口对象或自动匹配'
        },
        {
          name: 'element',
          label: '操作目标',
          type: 'element',
          required: true,
          description: '从元素库选择已捕获的元素，或捕获新元素'
        },
        {
          name: 'simulate_human',
          label: '模拟人工移动',
          type: 'boolean',
          defaultValue: true,
          description: '勾选后，鼠标会模拟人工移动轨迹；如元素被遮挡，可取消勾选直接移动到目标位置'
        },
        {
          name: 'show_mouse_track',
          label: '显示鼠标移动轨迹',
          type: 'boolean',
          defaultValue: false,
          description: '勾选显示完整鼠标移动轨迹，取消勾选直接显示最终结果'
        },
        {
          name: 'hover_position',
          label: '鼠标悬停位置',
          type: 'select',
          options: [
            { label: '中心点', value: 'center' },
            { label: '随机位置', value: 'random' },
            { label: '自定义', value: 'custom' },
          ],
          defaultValue: 'center',
          description: '选择悬停位置'
        },
        {
          name: 'wait_timeout',
          label: '等待元素存在(秒)',
          type: 'number',
          defaultValue: 10,
          min: 0,
          max: 300,
          description: '等待目标元素出现的超时时间'
        },
        {
          name: 'delay_after',
          label: '执行后延迟(秒)',
          type: 'number',
          defaultValue: 0,
          min: 0,
          max: 60,
          description: '指令执行完成后等待的时间'
        },
      ]
    },
  ],
  'desktop.type': [
    {
      section: '指令输入',
      fields: [
        {
          name: 'window_obj',
          label: '窗口对象',
          type: 'string',
          description: '之前绑定的窗口对象变量名（可选）',
          placeholder: 'window_obj'
        },
        {
          name: 'element_name',
          label: '目标元素',
          type: 'string',
          description: '输入框元素名称（可选，留空则输入到当前焦点位置）',
          placeholder: '用户名输入框'
        },
        {
          name: 'text',
          label: '输入内容',
          type: 'textarea',
          required: true,
          description: '要输入的文本内容',
          placeholder: '请输入文本...'
        },
        {
          name: 'input_method',
          label: '输入方式',
          type: 'select',
          options: [
            { label: '模拟键盘输入', value: 'simulate' },
            { label: '直接设置值', value: 'value' },
            { label: '逐字符输入', value: 'character' },
          ],
          defaultValue: 'simulate',
          description: '文本输入的方式'
        },
        {
          name: 'clear_first',
          label: '先清空内容',
          type: 'boolean',
          defaultValue: true,
          description: '输入前是否先清空原有内容'
        },
        {
          name: 'press_enter',
          label: '输入后按回车',
          type: 'boolean',
          defaultValue: false,
          description: '输入完成后是否模拟按回车键'
        },
      ]
    },
  ],
  'desktop.clear': [
    {
      section: '指令输入',
      fields: [
        {
          name: 'window_obj',
          label: '窗口对象',
          type: 'string',
          description: '之前绑定的窗口对象变量名（可选）',
          placeholder: 'window_obj'
        },
        {
          name: 'element_name',
          label: '目标元素',
          type: 'string',
          required: true,
          description: '要清空的输入框元素名称',
          placeholder: '用户名输入框'
        },
      ]
    },
  ],
  'desktop.getText': [
    {
      section: '指令输入',
      fields: [
        {
          name: 'window_obj',
          label: '窗口对象',
          type: 'string',
          description: '之前绑定的窗口对象变量名（可选）',
          placeholder: 'window_obj'
        },
        {
          name: 'element_name',
          label: '目标元素',
          type: 'string',
          required: true,
          description: '要获取文本的UI元素名称',
          placeholder: '文本标签'
        },
      ]
    },
    {
      section: '指令输出',
      fields: [
        {
          name: 'variable',
          label: '保存至变量',
          type: 'string',
          required: true,
          description: '将获取的文本保存到指定变量名',
          placeholder: 'text_result'
        },
      ]
    },
  ],
  'desktop.getAttribute': [
    {
      section: '指令输入',
      fields: [
        {
          name: 'window_obj',
          label: '窗口对象',
          type: 'string',
          description: '之前绑定的窗口对象变量名（可选）',
          placeholder: 'window_obj'
        },
        {
          name: 'element_name',
          label: '目标元素',
          type: 'string',
          required: true,
          description: '要获取属性的UI元素名称',
          placeholder: '复选框'
        },
        {
          name: 'attribute_name',
          label: '属性名称',
          type: 'select',
          required: true,
          options: [
            { label: '是否启用 (IsEnabled)', value: 'IsEnabled' },
            { label: '是否可见 (IsVisible)', value: 'IsVisible' },
            { label: '是否选中 (IsChecked)', value: 'IsChecked' },
            { label: '元素名称 (Name)', value: 'Name' },
            { label: '控件类型 (ControlType)', value: 'ControlType' },
            { label: '边界矩形 (BoundingRectangle)', value: 'BoundingRectangle' },
            { label: '帮助文本 (HelpText)', value: 'HelpText' },
          ],
          defaultValue: 'IsEnabled',
          description: '要获取的属性名称'
        },
      ]
    },
    {
      section: '指令输出',
      fields: [
        {
          name: 'variable',
          label: '保存至变量',
          type: 'string',
          required: true,
          description: '将获取的属性值保存到指定变量名',
          placeholder: 'attr_result'
        },
      ]
    },
  ],
  'desktop.exists': [
    {
      section: '指令输入',
      fields: [
        {
          name: 'window_obj',
          label: '窗口对象',
          type: 'string',
          description: '之前绑定的窗口对象变量名（可选）',
          placeholder: 'window_obj'
        },
        {
          name: 'element_name',
          label: '目标元素',
          type: 'string',
          required: true,
          description: '要检查的元素名称',
          placeholder: '确定按钮'
        },
        {
          name: 'wait_time',
          label: '等待时间(秒)',
          type: 'number',
          defaultValue: 0,
          description: '等待元素出现的时间（0表示不等待）'
        },
      ]
    },
    {
      section: '指令输出',
      fields: [
        {
          name: 'variable',
          label: '保存至变量',
          type: 'string',
          defaultValue: 'element_exists',
          description: '将检查结果（true/false）保存到变量',
          placeholder: 'element_exists'
        },
      ]
    },
  ],
  'desktop.wait': [
    {
      section: '指令输入',
      fields: [
        {
          name: 'window_obj',
          label: '窗口对象',
          type: 'string',
          description: '之前绑定的窗口对象变量名（可选）',
          placeholder: 'window_obj'
        },
        {
          name: 'element_name',
          label: '目标元素',
          type: 'string',
          required: true,
          description: '要等待的元素名称',
          placeholder: '加载完成提示'
        },
        {
          name: 'timeout',
          label: '超时时间(秒)',
          type: 'number',
          defaultValue: 10,
          description: '最大等待时间',
          min: 1,
          max: 300
        },
        {
          name: 'wait_disappear',
          label: '等待消失',
          type: 'boolean',
          defaultValue: false,
          description: '勾选后等待元素消失（而不是出现）'
        },
      ]
    },
  ],
  'desktop.activate': [
    {
      section: '指令输入',
      fields: [
        {
          name: 'window_obj',
          label: '窗口对象',
          type: 'string',
          description: '之前绑定的窗口对象变量名（可选）',
          placeholder: 'window_obj'
        },
        {
          name: 'window_title',
          label: '窗口标题',
          type: 'string',
          description: '要激活的窗口标题（如果没有窗口对象）',
          placeholder: '无标题 - 记事本'
        },
        {
          name: 'bring_to_front',
          label: '置于顶层',
          type: 'boolean',
          defaultValue: true,
          description: '是否将窗口置于最前面'
        },
      ]
    },
  ],
  'desktop.maximize': [
    {
      section: '指令输入',
      fields: [
        {
          name: 'window_obj',
          label: '窗口对象',
          type: 'string',
          description: '之前绑定的窗口对象变量名（可选）',
          placeholder: 'window_obj'
        },
        {
          name: 'window_title',
          label: '窗口标题',
          type: 'string',
          description: '要最大化的窗口标题（如果没有窗口对象）',
          placeholder: '无标题 - 记事本'
        },
      ]
    },
  ],
  'desktop.minimize': [
    {
      section: '指令输入',
      fields: [
        {
          name: 'window_obj',
          label: '窗口对象',
          type: 'string',
          description: '之前绑定的窗口对象变量名（可选）',
          placeholder: 'window_obj'
        },
        {
          name: 'window_title',
          label: '窗口标题',
          type: 'string',
          description: '要最小化的窗口标题（如果没有窗口对象）',
          placeholder: '无标题 - 记事本'
        },
      ]
    },
  ],
  'desktop.restore': [
    {
      section: '指令输入',
      fields: [
        {
          name: 'window_obj',
          label: '窗口对象',
          type: 'string',
          description: '之前绑定的窗口对象变量名（可选）',
          placeholder: 'window_obj'
        },
        {
          name: 'window_title',
          label: '窗口标题',
          type: 'string',
          description: '要恢复的窗口标题（如果没有窗口对象）',
          placeholder: '无标题 - 记事本'
        },
      ]
    },
  ],
  'desktop.getWindowInfo': [
    {
      section: '指令输入',
      fields: [
        {
          name: 'window_obj',
          label: '窗口对象',
          type: 'string',
          description: '之前绑定的窗口对象变量名（可选）',
          placeholder: 'window_obj'
        },
        {
          name: 'window_title',
          label: '窗口标题',
          type: 'string',
          description: '要获取信息的窗口标题（如果没有窗口对象）',
          placeholder: '无标题 - 记事本'
        },
        {
          name: 'info_type',
          label: '信息类型',
          type: 'select',
          options: [
            { label: '所有信息', value: 'all' },
            { label: '窗口标题', value: 'title' },
            { label: '窗口位置', value: 'position' },
            { label: '窗口大小', value: 'size' },
            { label: '是否激活', value: 'is_active' },
            { label: '是否最大化', value: 'is_maximized' },
            { label: '进程ID', value: 'process_id' },
            { label: '进程名称', value: 'process_name' },
          ],
          defaultValue: 'all',
          description: '要获取的窗口信息类型'
        },
      ]
    },
    {
      section: '指令输出',
      fields: [
        {
          name: 'variable',
          label: '保存至变量',
          type: 'string',
          defaultValue: 'window_info',
          description: '将窗口信息保存到指定变量名',
          placeholder: 'window_info'
        },
      ]
    },
  ],
  'desktop.screenshot': [
    {
      section: '指令输入',
      fields: [
        {
          name: 'window_obj',
          label: '窗口对象',
          type: 'string',
          description: '之前绑定的窗口对象变量名（可选，留空则截取全屏）',
          placeholder: 'window_obj'
        },
        {
          name: 'filename',
          label: '文件名',
          type: 'string',
          description: '截图保存的文件名（不含扩展名）',
          placeholder: 'screenshot'
        },
        {
          name: 'save_path',
          label: '保存路径',
          type: 'string',
          description: '截图保存的文件夹路径（可选，留空使用默认路径）',
          placeholder: 'C:\\Screenshots'
        },
      ]
    },
    {
      section: '指令输出',
      fields: [
        {
          name: 'variable',
          label: '保存文件路径至',
          type: 'string',
          defaultValue: 'screenshot_path',
          description: '将截图文件的完整路径保存到变量',
          placeholder: 'screenshot_path'
        },
      ]
    },
  ],
  'data.setVariable': [
    {
      section: '指令输入',
      fields: [
        {
          name: 'name',
          label: '变量名',
          type: 'string',
          required: true,
          description: '变量名称，用于后续引用',
          placeholder: 'myVariable'
        },
        {
          name: 'value',
          label: '变量值',
          type: 'textarea',
          required: true,
          description: '变量的值，可以是字符串、数字等',
          placeholder: '变量值...'
        },
      ]
    },
  ],
  'control.wait': [
    {
      section: '指令输入',
      fields: [
        {
          name: 'seconds',
          label: '等待秒数',
          type: 'number',
          required: true,
          defaultValue: 1,
          description: '等待的时间（秒）',
          min: 0,
          max: 3600
        },
      ]
    },
  ],
  'condition': [
    {
      section: '条件设置',
      fields: [
        {
          name: 'condition_type',
          label: '条件类型',
          type: 'select',
          required: true,
          options: [
            { label: '变量判断', value: 'variable' },
            { label: '元素存在', value: 'element_exists' },
          ],
          defaultValue: 'variable'
        },
        {
          name: 'variable',
          label: '变量名',
          type: 'string',
          description: '要判断的变量名',
          placeholder: '变量名'
        },
        {
          name: 'operator',
          label: '比较运算符',
          type: 'select',
          options: [
            { label: '等于', value: 'eq' },
            { label: '不等于', value: 'ne' },
            { label: '大于', value: 'gt' },
            { label: '小于', value: 'lt' },
            { label: '包含', value: 'contains' },
          ],
          defaultValue: 'eq'
        },
        {
          name: 'value',
          label: '比较值',
          type: 'string',
          description: '用于比较的值',
          placeholder: '比较值'
        },
      ]
    },
  ],
  'loop': [
    {
      section: '循环设置',
      fields: [
        {
          name: 'loop_type',
          label: '循环类型',
          type: 'select',
          required: true,
          options: [
            { label: '指定次数', value: 'count' },
            { label: '遍历列表', value: 'list' },
          ],
          defaultValue: 'count'
        },
        {
          name: 'count',
          label: '循环次数',
          type: 'number',
          defaultValue: 10,
          description: '循环执行的次数',
          min: 1
        },
        {
          name: 'list_variable',
          label: '列表变量',
          type: 'string',
          description: '要遍历的列表变量名',
          placeholder: 'myList'
        },
        {
          name: 'item_variable',
          label: '元素变量名',
          type: 'string',
          defaultValue: 'item',
          description: '每次循环中当前元素的变量名'
        },
      ]
    },
  ],
};

// 获取指令的参数定义
const getCommandParams = (type: string) => {
  return commandParams[type] || [];
};

// 渲染表单字段
const renderFormField = (param: any, value: any, onChange: (val: any) => void) => {
  const commonProps = {
    value,
    onChange: (e: any) => onChange(e?.target?.value ?? e),
    placeholder: param.placeholder,
    style: { width: '100%' },
  };

  switch (param.type) {
    case 'string':
      return <Input {...commonProps} prefix={param.icon} />;
    case 'textarea':
      return <TextArea {...commonProps} rows={3} />;
    case 'number':
      return (
        <InputNumber
          {...commonProps}
          min={param.min}
          max={param.max}
          style={{ width: '100%' }}
        />
      );
    case 'select':
      return (
        <Select {...commonProps}>
          {param.options?.map((opt: any) => (
            <Option key={opt.value} value={opt.value}>{opt.label}</Option>
          ))}
        </Select>
      );
    case 'boolean':
      return (
        <Switch
          checked={value}
          onChange={onChange}
        />
      );
    default:
      return <Input {...commonProps} />;
  }
};

export default function NodeConfigModal() {
  const { 
    configModalOpen, 
    editingStepId, 
    steps,
    closeConfigModal, 
    updateStep,
  } = useRPAStore();
  
  const [form] = Form.useForm();
  const [activeTab, setActiveTab] = useState('general');
  const [currentStep, setCurrentStep] = useState<FlowStep | null>(null);
  
  // 查找当前编辑的步骤
  useEffect(() => {
    if (editingStepId) {
      const findStep = (list: FlowStep[]): FlowStep | null => {
        for (const step of list) {
          if (step.id === editingStepId) return step;
          if (step.children) {
            const found = findStep(step.children);
            if (found) return found;
          }
        }
        return null;
      };
      
      const step = findStep(steps);
      setCurrentStep(step);
      
      if (step) {
        form.setFieldsValue({
          ...step.params,
          description: step.description,
        });
      }
    }
  }, [editingStepId, steps, form]);
  
  const handleOk = () => {
    form.validateFields().then((values) => {
      if (currentStep) {
        const { description, ...params } = values;
        updateStep(currentStep.id, { 
          params,
          description,
        });
        message.success('配置已保存');
        closeConfigModal();
      }
    });
  };
  
  const handleCancel = () => {
    closeConfigModal();
  };
  
  // 处理web.type的特殊保存
  const handleWebTypeSave = (params: any, description?: string) => {
    if (currentStep) {
      updateStep(currentStep.id, { 
        params,
        description,
      });
    }
  };
  
  // 运行当前指令
  const handleRunCurrent = () => {
    message.info('单步执行功能开发中...');
  };
  
  if (!currentStep) return null;
  
  // 如果是web.type类型，使用专用配置组件
  if (currentStep.type === 'web.type') {
    return (
      <WebTypeConfig
        visible={configModalOpen}
        step={currentStep}
        onClose={closeConfigModal}
        onSave={handleWebTypeSave}
      />
    );
  }
  
  // 如果是desktop.click类型，使用专用配置组件
  if (currentStep.type === 'desktop.click') {
    return (
      <DesktopClickConfig
        visible={configModalOpen}
        step={currentStep}
        onClose={closeConfigModal}
        onSave={handleWebTypeSave}
      />
    );
  }

  // 如果是desktop.hover类型，使用专用配置组件
  if (currentStep.type === 'desktop.hover') {
    return (
      <DesktopHoverConfig
        visible={configModalOpen}
        step={currentStep}
        onClose={closeConfigModal}
        onSave={handleWebTypeSave}
      />
    );
  }
  
  const paramSections = getCommandParams(currentStep.type);
  const hasParams = paramSections.length > 0;
  
  return (
    <Modal
      title={
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <GlobalOutlined style={{ fontSize: 20, color: '#1677ff' }} />
          <div>
            <div style={{ fontSize: 16, fontWeight: 500 }}>{currentStep.label}</div>
            <div style={{ fontSize: 12, color: '#8c8c8c' }}>
              使用指定浏览器打开网页以实现网页自动化
            </div>
          </div>
        </div>
      }
      open={configModalOpen}
      onOk={handleOk}
      onCancel={handleCancel}
      width={640}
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
            <Button onClick={handleCancel}>取消</Button>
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
            initialValues={currentStep.params}
            style={{ paddingTop: 16 }}
          >
            {hasParams ? (
              paramSections.map((section: any, sectionIndex: number) => (
                <div key={sectionIndex} style={{ marginBottom: 24 }}>
                  <div style={{ 
                    fontSize: 14, 
                    fontWeight: 500, 
                    color: '#262626',
                    marginBottom: 16,
                    paddingLeft: 8,
                    borderLeft: '3px solid #1677ff'
                  }}>
                    {section.section}
                  </div>
                  
                  {section.fields.map((param: any) => (
                    <Form.Item
                      key={param.name}
                      name={param.name}
                      label={
                        <span style={{ color: '#595959' }}>
                          {param.label}
                          {param.required && <span style={{ color: '#ff4d4f' }}> *</span>}
                          {param.description && (
                            <Tooltip title={param.description}>
                              <QuestionCircleOutlined style={{ marginLeft: 4, color: '#bfbfbf' }} />
                            </Tooltip>
                          )}
                        </span>
                      }
                      rules={param.required ? [{ required: true, message: `请输入${param.label}` }] : []}
                      style={{ marginBottom: 16 }}
                    >
                      {renderFormField(param, form.getFieldValue(param.name), (val) => {
                        form.setFieldsValue({ [param.name]: val });
                      })}
                    </Form.Item>
                  ))}
                </div>
              ))
            ) : (
              <div style={{ textAlign: 'center', padding: '40px 0', color: '#8c8c8c' }}>
                该指令无需配置参数
              </div>
            )}
            
            {/* 备注说明 */}
            <div style={{ marginTop: 24 }}>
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
    </Modal>
  );
}
