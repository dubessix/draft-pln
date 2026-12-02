import React, { useState } from 'react';
import useDraggable from '../../hooks/useDraggable';
import { getPersonalityTheme } from '../../theme/personalityTheme';

/**
 * WidgetContainer Component
 * Renders a draggable, collapsible glassmorphic wrapper modal.
 * Uses useDraggable hook for pointer tracking, supports double-click collapse states,
 * and configures active personality-based neon border accents.
 */
export const WIDGET_SCALE_W = 1.4;
export const WIDGET_SCALE_H = 1.45;

export default function WidgetContainer({ 
  widgetId,
  title, 
  onClose, 
  initialX = 150, 
  initialY = 150, 
  initialWidth = 320,
  initialHeight = 280,
  personality = "ultron", 
  children 
}) {
  // Jarvis-size panels: every widget opens ~40% bigger than its registry size.
  // Width/height stay capped by the workspace, so small screens never overflow.
  // Already-large panels (Memory Console) keep their own size.
  if (initialWidth < 600) {
    initialWidth = Math.round(initialWidth * WIDGET_SCALE_W);
    initialHeight = Math.round(initialHeight * WIDGET_SCALE_H);
  }
  // Center each newly opened widget in the available workspace; dragging remains available.
  const workspaceWidth = typeof window === 'undefined' ? initialWidth : Math.max(0, window.innerWidth - 56);
  const workspaceHeight = typeof window === 'undefined' ? initialHeight : window.innerHeight;
  const centeredX = Math.max(8, (workspaceWidth - Math.min(initialWidth, workspaceWidth - 16)) / 2);
  const centeredY = Math.max(8, (workspaceHeight - Math.min(initialHeight, workspaceHeight - 16)) / 2);
  const { position, handlePointerDown, isDragging } = useDraggable(
    centeredX,
    centeredY,
    initialWidth,
    initialHeight,
  );
  const [isCollapsed, setIsCollapsed] = useState(false);

  // Map active colors dynamically from the shared personality contract.
  const theme = getPersonalityTheme(personality);

  // Double-click header bar to toggle collapsed/expanded states (Requirement: remember collapsed state)
  const handleHeaderDoubleClick = () => {
    setIsCollapsed(!isCollapsed);
  };

  return (
    <div 
      style={{
        transform: `translate3d(${position.x}px, ${position.y}px, 0)`,
        position: 'absolute',
        top: 0,
        left: 0,
        zIndex: isDragging ? 1000 : 50,
        width: `min(${initialWidth}px, calc(100% - 16px))`,
        height: isCollapsed ? 'auto' : `min(${initialHeight}px, calc(100% - 16px))`,
        maxWidth: 'calc(100% - 16px)',
        maxHeight: 'calc(100% - 16px)',
        borderLeftColor: theme.primary,
        boxShadow: `0 0 20px ${theme.glow}`,
      }}
      className="ultron-widget-container flex flex-col overflow-hidden rounded-lg border border-l-[3px] border-white/5 bg-[#14141E]/85 font-mono cursor-default select-none backdrop-blur-2xl transition-shadow duration-300"
    >
      {/* Draggable Header Drag Bar */}
      <div 
        onPointerDown={handlePointerDown}
        onDoubleClick={handleHeaderDoubleClick}
        className="flex touch-none justify-between items-center bg-white/[0.02] border-b border-white/5 px-4 py-3 cursor-grab active:cursor-grabbing text-[#8B8B96]"
        title="Drag header to move. Double-click to collapse/expand."
      >
        <span className="text-[12px] uppercase font-bold tracking-widest text-[#F5F5F7]">
          {title} {isCollapsed && "(Collapsed)"}
        </span>
        <div className="flex items-center gap-3">
        <button type="button" className="no-drag text-[11px] text-[#8B8B96] hover:text-white" onClick={() => setIsCollapsed(value => !value)} aria-expanded={!isCollapsed} aria-label={`${isCollapsed ? 'Expand' : 'Collapse'} ${title}`}>
          {isCollapsed ? 'Expand' : 'Collapse'}
        </button>
        <button
          type="button"
          onClick={onClose}
          aria-label={`Close ${title}`}
          className="no-drag text-[11px] text-[#8B8B96] hover:text-rose-400 uppercase tracking-widest transition-colors"
        >
          Close
        </button>
        </div>
      </div>

      {/* Embedded Inner Children Viewport (Lazy rendered/hidden on collapse) */}
      {!isCollapsed && (
        <div className={`ultron-widget-body min-h-0 flex-1 overflow-x-hidden overflow-y-auto p-4 select-text no-visible-scrollbar`}>
          {children}
        </div>
      )}
    </div>
  );
}
