declare module 'reactflow' {
  import * as React from 'react';

  export interface Node<T = any> {
    id: string;
    type?: string;
    position: { x: number; y: number };
    data: T;
    style?: React.CSSProperties;
    className?: string;
    targetPosition?: string;
    sourcePosition?: string;
    hidden?: boolean;
    selected?: boolean;
    dragging?: boolean;
    draggable?: boolean;
    selectable?: boolean;
    connectable?: boolean;
    deletable?: boolean;
    dragHandle?: string;
    width?: number;
    height?: number;
    parentNode?: string;
    zIndex?: number;
    extent?: 'parent' | [[number, number], [number, number]];
    expandParent?: boolean;
    ariaLabel?: string;
    focusable?: boolean;
    style?: React.CSSProperties;
  }

  export interface Edge<T = any> {
    id: string;
    type?: string;
    source: string;
    target: string;
    sourceHandle?: string;
    targetHandle?: string;
    label?: string | React.ReactNode;
    labelStyle?: React.CSSProperties;
    labelShowBg?: boolean;
    labelBgStyle?: React.CSSProperties;
    labelBgPadding?: [number, number];
    labelBgBorderRadius?: number;
    style?: React.CSSProperties;
    animated?: boolean;
    hidden?: boolean;
    data?: T;
    className?: string;
    selected?: boolean;
    markerStart?: EdgeMarkerType;
    markerEnd?: EdgeMarkerType;
    zIndex?: number;
    ariaLabel?: string;
    focusable?: boolean;
    interactionWidth?: number;
  }

  export type EdgeMarkerType = {
    type: MarkerType;
    color?: string;
    width?: number;
    height?: number;
    markerUnits?: string;
    orient?: string;
    strokeWidth?: number;
  };

  export enum MarkerType {
    Arrow = 'arrow',
    ArrowClosed = 'arrowclosed',
  }

  export interface Connection {
    source: string | null;
    target: string | null;
    sourceHandle: string | null;
    targetHandle: string | null;
  }

  export interface ReactFlowProps {
    nodes: Node[];
    edges: Edge[];
    onNodesChange?: (changes: any[]) => void;
    onEdgesChange?: (changes: any[]) => void;
    onConnect?: (connection: Connection) => void;
    onNodeClick?: (event: React.MouseEvent, node: Node) => void;
    onPaneClick?: (event: React.MouseEvent) => void;
    onDragOver?: (event: React.DragEvent) => void;
    onDrop?: (event: React.DragEvent) => void;
    nodeTypes?: { [key: string]: React.ComponentType<NodeProps> };
    fitView?: boolean;
    attributionPosition?: string;
    deleteKeyCode?: string | string[];
    multiSelectionKeyCode?: string | string[];
    children?: React.ReactNode;
  }

  export interface NodeProps<T = any> {
    id: string;
    type: string;
    data: T;
    selected: boolean;
    isConnectable: boolean;
    xPos: number;
    yPos: number;
    dragging: boolean;
  }

  export interface HandleProps {
    type: 'source' | 'target';
    position: Position;
    isConnectable?: boolean;
    isConnectableStart?: boolean;
    isConnectableEnd?: boolean;
    onConnect?: (params: Connection) => void;
    style?: React.CSSProperties;
    className?: string;
    id?: string;
  }

  export enum Position {
    Left = 'left',
    Top = 'top',
    Right = 'right',
    Bottom = 'bottom',
  }

  export default function ReactFlow(props: ReactFlowProps): JSX.Element;
  export function Background(props: any): JSX.Element;
  export function Controls(props: any): JSX.Element;
  export function MiniMap(props: any): JSX.Element;
  export function Handle(props: HandleProps): JSX.Element;
  export function ReactFlowProvider(props: { children: React.ReactNode }): JSX.Element;
  
  export function useNodesState(initialNodes?: Node[]): [Node[], React.Dispatch<React.SetStateAction<Node[]>>, (changes: any[]) => void];
  export function useEdgesState(initialEdges?: Edge[]): [Edge[], React.Dispatch<React.SetStateAction<Edge[]>>, (changes: any[]) => void];
  export function useReactFlow(): { project: (position: { x: number; y: number }) => { x: number; y: number } };
  export function addEdge(edgeParams: Edge | Connection, edges: Edge[]): Edge[];
}

declare module 'reactflow/dist/style.css' {
  const content: string;
  export default content;
}
