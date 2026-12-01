import { afterEach, describe, expect, it, vi } from 'vitest';
import type { AgentResponse, AgentStreamEvent } from '@patient4d/contracts';
import mockAnswer from '@fixtures/agent-responses/stage-1.summary.json';
import { ApiDataSource } from './ApiDataSource';
import { DataError } from './DataSource';

const request = { patientId: 'p4d-hf-001', patientStateVersion: 1, question: 'Summarize' };

/** A response whose body arrives in the given chunks (split anywhere, even mid-event). */
function streamed(chunks: string[], status = 200) {
  const encoder = new TextEncoder();
  const body = new ReadableStream<Uint8Array>({
    start(controller) {
      chunks.forEach((c) => controller.enqueue(encoder.encode(c)));
      controller.close();
    },
  });
  return new Response(body, { status, headers: { 'Content-Type': 'text/event-stream' } });
}

const frame = (event: AgentStreamEvent) => `data: ${JSON.stringify(event)}\n\n`;

afterEach(() => vi.unstubAllGlobals());

describe('ApiDataSource.askStream', () => {
  it('passes thinking and steps on as they arrive, then resolves with the answer', async () => {
    const all = frame({ type: 'thinking', text: 'Weighing ' }) + frame({ type: 'thinking', text: 'the BNP.' })
      + frame({ type: 'step', label: 'Checking the open clinical questions' })
      + frame({ type: 'answer', response: mockAnswer as unknown as AgentResponse });
    const chunks = [all.slice(0, 17), all.slice(17, 90), all.slice(90)];
    vi.stubGlobal('fetch', vi.fn(async () => streamed(chunks)));
    const events: AgentStreamEvent[] = [];
    const answer = await new ApiDataSource('/api').askStream(request, (e) => events.push(e));
    expect(events.map((e) => e.type)).toEqual(['thinking', 'thinking', 'step']);
    expect(events.filter((e) => e.type === 'thinking').map((e) => e.text).join('')).toBe('Weighing the BNP.');
    expect(answer.assessment).toBe((mockAnswer as unknown as AgentResponse).assessment);
  });

  it('turns an error event or an HTTP error into a DataError', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => streamed([frame({ type: 'error', code: 'agent_unavailable', message: 'down' })])));
    await expect(new ApiDataSource('/api').askStream(request, () => {})).rejects.toMatchObject({ code: 'agent_unavailable' });
    vi.stubGlobal('fetch', vi.fn(async () => new Response(JSON.stringify({ error: { code: 'stale_state', message: 'changed' } }), { status: 409 })));
    await expect(new ApiDataSource('/api').askStream(request, () => {})).rejects.toBeInstanceOf(DataError);
  });

  it('fails clearly if the stream ends without an answer', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => streamed([frame({ type: 'step', label: 'x' })])));
    await expect(new ApiDataSource('/api').askStream(request, () => {})).rejects.toThrow('without an answer');
  });
});
