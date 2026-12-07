import { McpServer } from '@modelcontextprotocol/sdk/server/mcp.js';
import { WebStandardStreamableHTTPServerTransport } from '@modelcontextprotocol/sdk/server/webStandardStreamableHttp.js';
import { ask, askStructured } from './agent.js';
import { legacyAsk, mcpInput } from './contracts.js';

export async function handleMcp(request, origin, body) {
  const server = new McpServer({ name: 'Nexora NLWeb Demo', version: '3.0.0' });
  const transport = new WebStandardStreamableHTTPServerTransport({ enableJsonResponse: true });
  server.registerTool('ask', {
    description: 'Search the enterprise demo website using natural language and return structured results with page URLs.',
    inputSchema: mcpInput.shape,
  }, async input => {
    const data = typeof input.query === 'string'
      ? await ask(legacyAsk.parse(input), origin)
      : await askStructured(input, origin);
    return {
      content: [{ type: 'text', text: JSON.stringify(data) }],
      structuredContent: data,
    };
  });
  try {
    await server.connect(transport);
    return await transport.handleRequest(request, { parsedBody: body });
  } finally {
    await server.close();
  }
}
