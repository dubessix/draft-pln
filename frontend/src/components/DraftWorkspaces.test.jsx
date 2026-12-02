// @vitest-environment jsdom
import React from 'react';
import { render, screen, fireEvent, cleanup } from '@testing-library/react';
import { afterEach, it, expect, vi } from 'vitest';
import { DiagramDraft, WritingDraft, diagramSvg } from './DraftWorkspaces';
afterEach(cleanup);
it('generates escaped SVG, never executable markup', () => {
 const result = diagramSvg('<script>alert(1)</script>\nBuild & test');
 expect(result).not.toContain('<script>'); expect(result).toContain('&lt;script&gt;'); expect(result).toContain('Build &amp; test');
});
it('provides a live local diagram only after entering steps', () => {
 render(<DiagramDraft />); expect(screen.getByRole('button', { name: 'Download SVG' }).disabled).toBe(true);
 fireEvent.change(screen.getByLabelText('Diagram steps'), { target: { value: 'Plan\nBuild' } });
 expect(screen.getByRole('img', { name: /Sequential diagram/ })).toBeTruthy();
 expect(screen.getByRole('button', { name: 'Download SVG' }).disabled).toBe(false);
});
it('makes clear that writing drafts require an explicit download', () => {
 render(<WritingDraft />); expect(screen.getByRole('button', {name:'Download text'}).disabled).toBe(true);
 fireEvent.change(screen.getByLabelText('Writing draft'), {target:{value:'Draft'}});
 expect(screen.getByRole('button', {name:'Download text'}).disabled).toBe(false);
 expect(screen.getByText(/Reloading clears/)).toBeTruthy();
});

it('saves and restores drafts only when requested and protects the current draft', () => {
 localStorage.clear(); render(<WritingDraft />); const input = screen.getByLabelText('Writing draft');
 fireEvent.change(input, {target:{value:'First draft'}}); fireEvent.click(screen.getByRole('button',{name:'Save Draft in browser'}));
 expect(localStorage.getItem('ultron.v3.writingDraft')).toBe('First draft');
 fireEvent.change(input, {target:{value:'Unfinished'}}); const confirm = vi.spyOn(window, 'confirm').mockReturnValue(false);
 fireEvent.click(screen.getByRole('button',{name:'Restore saved draft'})); expect(input.value).toBe('Unfinished');
 confirm.mockReturnValue(true); fireEvent.click(screen.getByRole('button',{name:'Restore saved draft'})); expect(input.value).toBe('First draft'); confirm.mockRestore(); localStorage.clear();
});
