import { z } from 'zod';

export const mode = z.enum(['list', 'summarize', 'generate']);
const text = z.string().max(1200).trim().min(1);
const history = z.array(z.object({
  role: z.enum(['user', 'assistant']), content: z.string().max(2400),
})).max(8).default([]);
const previousIds = z.array(z.string()).max(8).default([]);

export const legacyAsk = z.object({
  query: text, mode: mode.default('generate'), history, previous_ids: previousIds,
});
const structuredQuery = z.object({ text });
const context = z.object({ prev: z.array(z.string()).max(8).default([]) }).prefault({});
const prefer = z.object({
  mode: z.enum(['list', 'summarize', 'list, summarize', 'list,summarize']).default('summarize'),
  streaming: z.literal(false).default(false),
  response_format: z.literal('conversational_search').default('conversational_search'),
}).prefault({});
const structuredAsk = z.object({ query: structuredQuery, context, prefer });

export const askInput = z.union([legacyAsk, structuredAsk]);

export const mcpInput = z.object({
  query: z.union([text, structuredQuery]),
  mode: mode.default('generate'),
  context,
  prefer,
});

export const demoInput = z.object({
  kind: z.enum(['consultation', 'support', 'application', 'partner']),
  topic: z.string().min(1).max(100),
  scenario: z.string().min(1).max(600),
});
