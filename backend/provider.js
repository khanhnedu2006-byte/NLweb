export function settings() {
  return {
    key: (process.env.FPT_API_KEY ?? '').trim(),
    base: (process.env.FPT_BASE_URL ?? 'https://mkp-api.fptcloud.com').trim().replace(/\/+$/, ''),
    model: (process.env.FPT_MODEL ?? 'gemma-4-31B-it').trim(),
    access: (process.env.DEMO_ACCESS_TOKEN ?? '').trim(),
  };
}

export class ProviderError extends Error {}

const maxConcurrent = 3;
let active = 0;

export async function complete(messages, config, fetcher = fetch) {
  if (active >= maxConcurrent) {
    throw new ProviderError('FPT Cloud đang bận. Hệ thống sử dụng tìm kiếm cục bộ.');
  }
  active++;
  const { base, key, model } = config;
  const endpoint = base.endsWith('/chat/completions') ? base : base + '/chat/completions';
  const options = {
    method: 'POST',
    headers: { Authorization: 'Bearer ' + key, 'Content-Type': 'application/json' },
    body: JSON.stringify({ model, messages, temperature: 0.1, max_tokens: 1000, stream: false }),
    cache: 'no-store',
    signal: AbortSignal.timeout(35_000),
  };
  try {
    let response = await fetcher(endpoint, options);
    if ([404, 405].includes(response.status) && !/\/(?:v1|chat\/completions)$/.test(base)) {
      await response.body?.cancel();
      response = await fetcher(base + '/v1/chat/completions', options);
    }
    if (!response.ok) {
      await response.body?.cancel();
      if (response.status === 429) throw new ProviderError('FPT Cloud đang giới hạn lượt gọi. Hãy thử lại sau.');
      if ([401, 403].includes(response.status)) {
        throw new ProviderError('FPT Cloud từ chối xác thực. Hãy kiểm tra API key và quyền model.');
      }
      throw new ProviderError('FPT Cloud trả lỗi HTTP ' + response.status + '. Kiểm tra endpoint và model.');
    }
    const payload = await response.json();
    const answer = (payload?.data ?? payload)?.choices?.[0]?.message?.content;
    if (typeof answer === 'string' && answer.trim()) return answer;
    throw new ProviderError('Không đọc được phản hồi từ FPT Cloud. Kiểm tra cấu hình API.');
  } catch (error) {
    if (error instanceof ProviderError) throw error;
    if (options.signal.aborted) throw new ProviderError('FPT Cloud phản hồi quá chậm. Hãy thử lại.');
    throw new ProviderError('Không đọc được phản hồi từ FPT Cloud. Kiểm tra cấu hình API.');
  } finally {
    active--;
  }
}
