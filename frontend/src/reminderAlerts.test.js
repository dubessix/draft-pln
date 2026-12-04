// @vitest-environment jsdom
import { beforeEach, describe, expect, it, vi } from 'vitest';
import {
  awaySpeech,
  connectEvents,
  itemsFromEvent,
  planForEvent,
  planForReturn,
  readQueue,
} from './reminderAlerts';

const live = (title, extra = {}) => ({
  type: 'reminder_triggered',
  reminder: { id: `r-${title}`, inbox_id: `i-${title}`, type: 'reminder', title, when_local: '10:00 AM today', late: false, ...extra },
  speech: `Sir, reminder: ${title}.`,
});

describe('reminder alerts', () => {
  beforeEach(() => localStorage.clear());

  it('speaks right away when the owner is at the screen', () => {
    const plan = planForEvent(live('drink water'), { hidden: false });
    expect(plan.action).toBe('speak');
    expect(plan.text).toBe('Sir, reminder: drink water.');
    expect(readQueue()).toEqual([]);
  });

  it('keeps reminders while away and says them on return, once', () => {
    expect(planForEvent(live('call Rahul', { late: true, when_local: '10:00 AM today' }), { hidden: true }).action).toBe('queue');
    expect(planForEvent(live('gym'), { hidden: true }).action).toBe('queue');
    planForEvent(live('gym'), { hidden: true }); // duplicate ignored
    expect(readQueue()).toHaveLength(2);

    const back = planForReturn();
    expect(back.action).toBe('speak');
    expect(back.text).toBe(
      'Welcome back, Sir. While you were away, 2 reminders: call Rahul, set for 10:00 AM today; and gym.',
    );
    expect(planForReturn().action).toBe('ignore');
  });

  it('uses the backend summary for reminders missed while the app was closed', () => {
    const event = {
      type: 'missed_reminders',
      items: [{ id: 'a', inbox_id: 'x', type: 'alarm', title: 'standup', when_local: '9:00 AM today', late: true }],
      speech: 'Welcome back, Sir. While you were away, one reminder: standup, set for 9:00 AM today.',
    };
    expect(itemsFromEvent(event)[0].kind).toBe('alarm');
    expect(planForEvent(event, { hidden: false }).text).toBe(event.speech);
  });

  it('never reads symbols aloud', () => {
    const text = awaySpeech([{ key: 'k', title: 'call_#Rahul*', late: false }]);
    expect(text).toBe('Welcome back, Sir. While you were away, one reminder: call Rahul.');
  });

  it('ignores unrelated events', () => {
    expect(planForEvent({ type: 'emergency_alert' }, { hidden: false }).action).toBe('ignore');
  });

  // Cycle 2: care moments carry their voice — the speaker honours the tag.
  it('zora-tagged care moment keeps her voice', () => {
    const plan = planForEvent({
      type: 'heads_up', kind: 'stress_care', title: 'Thinking of you',
      speech: 'Sir, rough day, I could tell.', personality: 'zora', minutes: 1,
    }, { hidden: false });
    expect(plan.action).toBe('speak');
    expect(plan.personality).toBe('zora');
  });

  it('ultron-tagged heads-up keeps the butler voice', () => {
    const plan = planForEvent({
      type: 'heads_up', kind: 'deadline', title: 'Assignment',
      speech: 'Sir, heads up: Assignment is due in 45 minutes.', personality: 'ultron', minutes: 45,
    }, { hidden: false });
    expect(plan.personality).toBe('ultron');
  });

  it('zora delivers the briefing when her care follow-up rides in it', () => {
    const plan = planForEvent({
      type: 'arrival_briefing', speech: 'Welcome back. How did the exam go?',
      personality: 'zora',
    }, { hidden: false });
    expect(plan.action).toBe('speak');
    expect(plan.personality).toBe('zora');
  });

  it('untagged events leave the voice to the active personality', () => {
    const plan = planForEvent(live('drink water'), { hidden: false });
    expect(plan.personality).toBeUndefined();
  });

  it('reconnects with backoff and stops cleanly', () => {
    const sockets = [];
    class FakeSocket { constructor(url) { this.url = url; sockets.push(this); } close() {} }
    const timers = [];
    const onEvent = vi.fn();
    const stop = connectEvents('ws://x/ws/events', onEvent, {
      WebSocketImpl: FakeSocket,
      setTimer: (fn, ms) => { timers.push({ fn, ms }); return timers.length; },
      clearTimer: () => {},
    });
    sockets[0].onmessage({ data: JSON.stringify({ type: 'reminder_triggered' }) });
    expect(onEvent).toHaveBeenCalledTimes(1);
    sockets[0].onclose();
    expect(timers[0].ms).toBe(2000);
    timers[0].fn();
    expect(sockets).toHaveLength(2);
    sockets[1].onclose();
    expect(timers[1].ms).toBe(4000);
    stop();
    timers[1].fn();
    expect(sockets).toHaveLength(2); // no reconnect after stop
  });
});

// Cycle 3 (PH 3.1): capture timing scales with the command length.
import { silenceDelay } from './hooks/useVoice';

describe('adaptive capture timing', () => {
  it('short commands cut fast', () => {
    expect(silenceDelay('stop')).toBe(1400);
    expect(silenceDelay('open code')).toBe(1400);
  });

  it('medium commands keep the natural base window', () => {
    expect(silenceDelay('show my notes from today please')).toBe(1800);
  });

  it('long sentences keep full human-pause room', () => {
    expect(silenceDelay('please remember that my exam is on friday and I need a plan')).toBe(2400);
  });
});
