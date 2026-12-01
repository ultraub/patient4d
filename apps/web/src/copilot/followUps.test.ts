import { describe, expect, it } from 'vitest';
import type { AgentResponse } from '@patient4d/contracts';
import { suggestionChips } from './followUps';

const STARTERS = ['Summarize the patient\'s current condition.'];
const answer = (followUpQuestions?: string[]) => ({ followUpQuestions } as AgentResponse);

describe('suggestionChips', () => {
  it('shows the starters before anything is asked', () => {
    expect(suggestionChips([], 1, STARTERS)).toEqual({ chips: STARTERS, followUps: false });
  });

  it('replaces the starters with the last answer\'s follow-ups', () => {
    const messages = [{ version: 1 }, { version: 1, response: answer(['What would an echo clarify?']) }];
    expect(suggestionChips(messages, 1, STARTERS)).toEqual({ chips: ['What would an echo clarify?'], followUps: true });
  });

  it('falls back to the starters once the record has changed since the answer', () => {
    const messages = [{ version: 1, response: answer(['What would an echo clarify?']) }];
    expect(suggestionChips(messages, 2, STARTERS).chips).toEqual(STARTERS);
  });

  it('falls back when the last message is not an answer or has no follow-ups', () => {
    expect(suggestionChips([{ version: 1, response: answer(['x']) }, { version: 1 }], 1, STARTERS).chips).toEqual(STARTERS);
    expect(suggestionChips([{ version: 1, response: answer() }], 1, STARTERS).chips).toEqual(STARTERS);
  });
});
