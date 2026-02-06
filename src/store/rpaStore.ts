import { create } from 'zustand';

// 指令参数定义
export interface ParamDefinition {
  name: string;
  label: string;
  type: 'string' | 'number' | 'boolean' | 'select' | 'textarea' | 'variable' | 'element';
  required?: boolean;
  defaultValue?: any;
  options?: { label: string; value: string }[];
  description?: string;
}

// 指令定义
export interface CommandDefinition {
  type: string;
  label: string;
  icon?: string;
  category: string;
  description?: string;
  params?: ParamDefinition[];
  outputs?: { name: string; label: string; type: string }[];
}

// 流程步骤
export interface FlowStep {
  id: string;
  type: string;
  label: string;
  icon?: string;
  params: Record<string, any>;
  outputs?: Record<string, string>;
  description?: string;
  isExpanded?: boolean;
  isDisabled?: boolean;
  children?: FlowStep[]; // 用于条件/循环的子步骤
}

// 执行状态
export type ExecutionStatus = 'idle' | 'running' | 'paused' | 'completed' | 'error';

// 日志条目
export interface LogEntry {
  id: string;
  timestamp: number;
  level: 'info' | 'warn' | 'error' | 'success';
  message: string;
  stepId?: string;
}

// 变量
export interface Variable {
  name: string;
  value: any;
  type: string;
}

// 元素定义 - 类似影刀的元素库
export interface ElementDefinition {
  id: string;
  name: string;
  selector: string;
  selectorType: 'css' | 'xpath' | 'id' | 'name' | 'desktop' | 'automationId' | 'default' | 'cv' | 'composite';
  tagName: string;
  description?: string;
  // 元素属性（用于元素编辑器）
  attributes?: Record<string, any>;
  // 元素层级路径
  domPath?: string[];
  // 捕获时间
  capturedAt?: number;
  // 所属网页
  pageId?: string;
  // 元素类型: web | desktop
  elementType?: 'web' | 'desktop';
  // 桌面元素特有
  locatorSuggestions?: Array<{
    type: string;
    value: string;
    priority: string;
  }>;
  boundingRectangle?: {
    left: number;
    top: number;
    width: number;
    height: number;
  };
}

// 网页对象定义
export interface PageObject {
  id: string;
  name: string;
  url: string;
  title?: string;
  browser?: string;
  createdAt: number;
}

interface RPAState {
  // 流程数据 - 改为列表式结构
  steps: FlowStep[];
  selectedStepId: string | null;
  expandedStepIds: string[];
  
  // 当前编辑的流程信息
  flowName: string;
  flowDescription: string;
  
  // 执行状态
  executionStatus: ExecutionStatus;
  executingStepId: string | null;
  executionStartTime: number | null;
  executionPausedTime: number | null;
  executionElapsedTime: number; // 已执行时间（毫秒）
  variables: Variable[];
  logs: LogEntry[];
  
  // 录制状态
  isRecording: boolean;
  
  // WebSocket连接
  wsConnected: boolean;
  
  // 配置弹窗状态
  configModalOpen: boolean;
  editingStepId: string | null;
  
  // 元素库
  elementLibrary: ElementDefinition[];
  // 网页对象列表
  pageObjects: PageObject[];
  
  // Actions
  setSteps: (steps: FlowStep[] | ((prev: FlowStep[]) => FlowStep[])) => void;
  addStep: (step: FlowStep, parentId?: string | null, index?: number) => void;
  updateStep: (stepId: string, updates: Partial<FlowStep>) => void;
  updateStepParams: (stepId: string, params: Record<string, any>) => void;
  removeStep: (stepId: string) => void;
  moveStep: (stepId: string, direction: 'up' | 'down') => void;
  setSelectedStepId: (stepId: string | null) => void;
  toggleStepExpanded: (stepId: string) => void;
  toggleStepDisabled: (stepId: string) => void;
  
  // 配置弹窗
  openConfigModal: (stepId: string) => void;
  closeConfigModal: () => void;
  
  // 执行控制
  setExecutionStatus: (status: ExecutionStatus) => void;
  setExecutingStepId: (stepId: string | null) => void;
  startExecution: () => void;
  pauseExecution: () => void;
  resumeExecution: () => void;
  stopExecution: () => void;
  getExecutionTime: () => number;
  addLog: (entry: LogEntry) => void;
  clearLogs: () => void;
  setVariables: (variables: Variable[]) => void;
  
  // 录制控制
  setRecording: (recording: boolean) => void;
  
  // WebSocket
  setWsConnected: (connected: boolean) => void;
  
  // 流程操作
  createNewFlow: () => void;
  loadFlow: (flowData: any) => void;
  exportFlow: () => any;
  setFlowInfo: (name: string, description?: string) => void;
  
  // 元素库操作
  addElement: (element: ElementDefinition) => void;
  updateElement: (id: string, updates: Partial<ElementDefinition>) => void;
  removeElement: (id: string) => void;
  getElementById: (id: string) => ElementDefinition | undefined;
  
  // 网页对象操作
  addPageObject: (page: PageObject) => void;
  updatePageObject: (id: string, updates: Partial<PageObject>) => void;
  removePageObject: (id: string) => void;
  getPageObjectById: (id: string) => PageObject | undefined;
}

// 生成唯一ID
const generateId = () => `step_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;

// 递归查找步骤
const findStepById = (steps: FlowStep[], id: string): FlowStep | null => {
  for (const step of steps) {
    if (step.id === id) return step;
    if (step.children) {
      const found = findStepById(step.children, id);
      if (found) return found;
    }
  }
  return null;
};

// 递归更新步骤
const updateStepRecursive = (steps: FlowStep[], id: string, updates: Partial<FlowStep>): FlowStep[] => {
  return steps.map(step => {
    if (step.id === id) {
      return { ...step, ...updates };
    }
    if (step.children) {
      return { ...step, children: updateStepRecursive(step.children, id, updates) };
    }
    return step;
  });
};

// 递归删除步骤
const removeStepRecursive = (steps: FlowStep[], id: string): FlowStep[] => {
  return steps.filter(step => step.id !== id).map(step => {
    if (step.children) {
      return { ...step, children: removeStepRecursive(step.children, id) };
    }
    return step;
  });
};

// 递归查找父步骤
const findParentStep = (steps: FlowStep[], childId: string): FlowStep | null => {
  for (const step of steps) {
    if (step.children?.some(child => child.id === childId)) {
      return step;
    }
    if (step.children) {
      const found = findParentStep(step.children, childId);
      if (found) return found;
    }
  }
  return null;
};

// 递归查找步骤列表（同级）
const findStepList = (steps: FlowStep[], stepId: string): FlowStep[] | null => {
  for (let i = 0; i < steps.length; i++) {
    if (steps[i].id === stepId) return steps;
    if (steps[i].children) {
      const found = findStepList(steps[i].children!, stepId);
      if (found) return found;
    }
  }
  return null;
};

export const useRPAStore = create<RPAState>((set, get) => ({
  // 初始状态
  steps: [],
  selectedStepId: null,
  expandedStepIds: [],
  flowName: '未命名应用',
  flowDescription: '',
  executionStatus: 'idle',
  executingStepId: null,
  executionStartTime: null,
  executionPausedTime: null,
  executionElapsedTime: 0,
  variables: [],
  logs: [],
  isRecording: false,
  wsConnected: false,
  configModalOpen: false,
  editingStepId: null,
  elementLibrary: [],
  pageObjects: [],

  // 步骤操作
  setSteps: (steps) => {
    if (typeof steps === 'function') {
      set((state) => ({ steps: steps(state.steps) }));
    } else {
      set({ steps });
    }
  },

  addStep: (step, parentId = null, index = -1) => {
    set((state) => {
      const newStep = { ...step, id: step.id || generateId() };
      
      if (!parentId) {
        // 添加到根级别
        const newSteps = [...state.steps];
        if (index >= 0 && index < newSteps.length) {
          newSteps.splice(index, 0, newStep);
        } else {
          // 默认添加到开始节点之后
          const startIndex = newSteps.findIndex(s => s.type === 'start');
          if (startIndex >= 0) {
            newSteps.splice(startIndex + 1, 0, newStep);
          } else {
            newSteps.push(newStep);
          }
        }
        return { steps: newSteps };
      } else {
        // 添加到父步骤的子列表
        const newSteps = state.steps.map(s => {
          if (s.id === parentId) {
            const children = [...(s.children || [])];
            if (index >= 0 && index < children.length) {
              children.splice(index, 0, newStep);
            } else {
              children.push(newStep);
            }
            return { ...s, children };
          }
          if (s.children) {
            return { ...s, children: addStepToChildren(s.children, parentId, newStep, index) };
          }
          return s;
        });
        return { steps: newSteps };
      }
    });
  },

  updateStep: (stepId, updates) => {
    set((state) => ({
      steps: updateStepRecursive(state.steps, stepId, updates),
    }));
  },

  updateStepParams: (stepId, params) => {
    set((state) => ({
      steps: updateStepRecursive(state.steps, stepId, { params: { ...findStepById(state.steps, stepId)?.params, ...params } }),
    }));
  },

  removeStep: (stepId) => {
    set((state) => ({
      steps: removeStepRecursive(state.steps, stepId),
      selectedStepId: state.selectedStepId === stepId ? null : state.selectedStepId,
    }));
  },

  moveStep: (stepId, direction) => {
    set((state) => {
      const stepList = findStepList(state.steps, stepId);
      if (!stepList) return state;
      
      const index = stepList.findIndex(s => s.id === stepId);
      if (index < 0) return state;
      
      if (direction === 'up' && index > 0) {
        [stepList[index], stepList[index - 1]] = [stepList[index - 1], stepList[index]];
      } else if (direction === 'down' && index < stepList.length - 1) {
        [stepList[index], stepList[index + 1]] = [stepList[index + 1], stepList[index]];
      }
      
      return { steps: [...state.steps] };
    });
  },

  setSelectedStepId: (stepId) => set({ selectedStepId: stepId }),

  toggleStepExpanded: (stepId) => {
    set((state) => {
      const expanded = state.expandedStepIds.includes(stepId);
      return {
        expandedStepIds: expanded
          ? state.expandedStepIds.filter(id => id !== stepId)
          : [...state.expandedStepIds, stepId],
      };
    });
  },

  toggleStepDisabled: (stepId) => {
    set((state) => ({
      steps: updateStepRecursive(state.steps, stepId, { 
        isDisabled: !findStepById(state.steps, stepId)?.isDisabled 
      }),
    }));
  },

  // 配置弹窗
  openConfigModal: (stepId) => set({ configModalOpen: true, editingStepId: stepId }),
  closeConfigModal: () => set({ configModalOpen: false, editingStepId: null }),

  // 执行状态
  setExecutionStatus: (status) => set({ executionStatus: status }),
  setExecutingStepId: (stepId) => set({ executingStepId: stepId }),
  
  startExecution: () => set({
    executionStatus: 'running',
    executionStartTime: Date.now(),
    executionPausedTime: null,
    executionElapsedTime: 0,
  }),
  
  pauseExecution: () => set((state) => ({
    executionStatus: 'paused',
    executionPausedTime: Date.now(),
    executionElapsedTime: state.executionStartTime 
      ? state.executionElapsedTime + (Date.now() - state.executionStartTime)
      : state.executionElapsedTime,
  })),
  
  resumeExecution: () => set({
    executionStatus: 'running',
    executionStartTime: Date.now(),
    executionPausedTime: null,
  }),
  
  stopExecution: () => set({
    executionStatus: 'idle',
    executingStepId: null,
    executionStartTime: null,
    executionPausedTime: null,
    executionElapsedTime: 0,
  }),
  
  getExecutionTime: () => {
    const state = get();
    if (!state.executionStartTime) return 0;
    if (state.executionStatus === 'paused') {
      return state.executionElapsedTime;
    }
    return state.executionElapsedTime + (Date.now() - state.executionStartTime);
  },

  addLog: (entry) => {
    set((state) => ({
      logs: [{ ...entry, id: entry.id || generateId() }, ...state.logs].slice(0, 1000),
    }));
  },

  clearLogs: () => set({ logs: [] }),

  setVariables: (variables) => set({ variables }),

  // 录制
  setRecording: (recording) => set({ isRecording: recording }),

  // WebSocket
  setWsConnected: (connected) => set({ wsConnected: connected }),

  // 流程操作
  createNewFlow: () => {
    const startId = generateId();
    const endId = generateId();
    
    set({
      steps: [
        { id: startId, type: 'start', label: '开始', params: {} },
        { id: endId, type: 'end', label: '结束', params: {} },
      ],
      selectedStepId: null,
      expandedStepIds: [],
      flowName: '未命名应用',
      flowDescription: '',
      logs: [],
      variables: [],
      elementLibrary: [],
      pageObjects: [],
    });
  },

  loadFlow: (flowData) => {
    set({
      steps: flowData.steps || [],
      flowName: flowData.name || '未命名应用',
      flowDescription: flowData.description || '',
    });
  },

  exportFlow: () => {
    const state = get();
    return {
      id: `flow_${Date.now()}`,
      name: state.flowName,
      description: state.flowDescription,
      steps: state.steps,
      exportTime: new Date().toISOString(),
    };
  },

  setFlowInfo: (name, description = '') => set({ flowName: name, flowDescription: description }),

  // 元素库操作
  addElement: (element) => {
    set((state) => ({
      elementLibrary: [...state.elementLibrary, element]
    }));
  },
  updateElement: (id, updates) => {
    set((state) => ({
      elementLibrary: state.elementLibrary.map(el =>
        el.id === id ? { ...el, ...updates } : el
      )
    }));
  },
  removeElement: (id) => {
    set((state) => ({
      elementLibrary: state.elementLibrary.filter(el => el.id !== id)
    }));
  },
  getElementById: (id) => {
    return get().elementLibrary.find(el => el.id === id);
  },

  // 网页对象操作
  addPageObject: (page) => {
    set((state) => ({
      pageObjects: [...state.pageObjects, page]
    }));
  },
  updatePageObject: (id, updates) => {
    set((state) => ({
      pageObjects: state.pageObjects.map(p =>
        p.id === id ? { ...p, ...updates } : p
      )
    }));
  },
  removePageObject: (id) => {
    set((state) => ({
      pageObjects: state.pageObjects.filter(p => p.id !== id)
    }));
  },
  getPageObjectById: (id) => {
    return get().pageObjects.find(p => p.id === id);
  },
}));

// 辅助函数：递归添加子步骤
const addStepToChildren = (steps: FlowStep[], parentId: string, newStep: FlowStep, index: number): FlowStep[] => {
  return steps.map(s => {
    if (s.id === parentId) {
      const children = [...(s.children || [])];
      if (index >= 0 && index < children.length) {
        children.splice(index, 0, newStep);
      } else {
        children.push(newStep);
      }
      return { ...s, children };
    }
    if (s.children) {
      return { ...s, children: addStepToChildren(s.children, parentId, newStep, index) };
    }
    return s;
  });
};

// 初始化默认流程
useRPAStore.getState().createNewFlow();
