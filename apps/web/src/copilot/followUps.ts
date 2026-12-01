import type { AgentResponse } from '@patient4d/contracts';

interface MessageLike {
  response?: AgentResponse;
  version: number;
}

/**
 * Which suggestion chips the copilot shows. After an answer, its follow-up
 * questions replace the starters, unless the record has changed since that
 * answer (then its follow-ups may no longer fit) or the last message is not
 * an answer (for example an error).
 */
export function suggestionChips(
  messages: MessageLike[],
  currentVersion: number,
  starters: string[],
): { chips: string[]; followUps: boolean } {
  const last = messages[messages.length - 1];
  const followUps = last?.response && last.version >= currentVersion ? last.response.followUpQuestions ?? [] : [];
  return followUps.length > 0 ? { chips: followUps, followUps: true } : { chips: starters, followUps: false };
}
