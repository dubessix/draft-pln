// @vitest-environment jsdom
import React from 'react';
import { render, screen, fireEvent, cleanup } from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';
import WidgetContainer from './WidgetContainer';
afterEach(cleanup);
it('offers keyboard-accessible collapse, expand, and close controls', () => {
 const close = vi.fn(); render(<WidgetContainer title="Planner" onClose={close}>Content</WidgetContainer>);
 expect(screen.getByText('Content')).toBeTruthy(); fireEvent.click(screen.getByRole('button',{name:'Collapse Planner'}));
 expect(screen.queryByText('Content')).toBeNull(); expect(screen.getByRole('button',{name:'Expand Planner'}).getAttribute('aria-expanded')).toBe('false');
 fireEvent.click(screen.getByRole('button',{name:'Expand Planner'})); expect(screen.getByText('Content')).toBeTruthy();
 fireEvent.click(screen.getByRole('button',{name:'Close Planner'})); expect(close).toHaveBeenCalledTimes(1);
});
