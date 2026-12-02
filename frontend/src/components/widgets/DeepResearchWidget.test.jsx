// @vitest-environment jsdom
import React from 'react';
import { render, screen, fireEvent, waitFor, cleanup } from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';
const mocks = vi.hoisted(() => ({executeTool:vi.fn()}));
vi.mock('../../api', () => mocks);
import DeepResearchWidget, { safeResearchUrl } from './DeepResearchWidget';
afterEach(() => { cleanup(); vi.clearAllMocks(); });
it('accepts only explicit web links without embedded credentials', () => {
 expect(safeResearchUrl('https://example.com/a')).toBe('https://example.com/a');
 for (const url of ['javascript:alert(1)', 'data:text/html,hello', 'file:///etc/passwd', 'https://user:pw@example.com', '/relative', 'nonsense']) expect(safeResearchUrl(url)).toBeNull();
});
it('marks unsafe research links rather than making them clickable', async () => {
 mocks.executeTool.mockResolvedValue({success:true,data:{topic:'test',summary:'summary',sources:[{name:'Bad',url:'javascript:alert(1)'},{name:'Good',url:'https://example.com'}]}});
 render(<DeepResearchWidget />); fireEvent.change(screen.getByPlaceholderText(/Research a topic/),{target:{value:'test'}}); fireEvent.click(screen.getByRole('button',{name:'Run'}));
 await waitFor(() => expect(screen.getByText(/invalid or unsafe URL/)).toBeTruthy());
 expect(screen.getByRole('link',{name:'Good'}).getAttribute('href')).toBe('https://example.com/'); expect(screen.queryByRole('link',{name:'Bad'})).toBeNull();
});
