// Adds the internal service secret on the development server, so it never ships
// in the browser bundle. It is added only when a page served by this dev server,
// on this machine, makes the request: without that check any website open in the
// same browser could send signed requests through the proxy.

type Headers = Record<string, string | string[] | undefined>
export interface ProxiedRequest {
  headers: Headers
  socket: { remoteAddress?: string }
}
interface ProxyServer {
  on(
    event: 'proxyReq',
    listener: (proxyReq: { setHeader(name: string, value: string): void }, req: ProxiedRequest) => void,
  ): unknown
}

const LOOPBACK = new Set(['127.0.0.1', '::1', '::ffff:127.0.0.1'])

export function isOwnPageRequest(req: ProxiedRequest): boolean {
  return (
    req.headers['sec-fetch-site'] === 'same-origin' &&
    LOOPBACK.has(req.socket.remoteAddress ?? '')
  )
}

export function withInternalSecret<T extends object>(
  proxy: Record<string, T>,
  prefixes: readonly string[],
  secret: string | undefined,
): Record<string, T & { configure?: (server: ProxyServer) => void }> {
  if (!secret) return proxy
  const configure = (server: ProxyServer) => {
    server.on('proxyReq', (proxyReq, req) => {
      if (isOwnPageRequest(req)) proxyReq.setHeader('X-Internal-Secret', secret)
    })
  }
  return Object.fromEntries(
    Object.entries(proxy).map(([prefix, options]) => [
      prefix,
      prefixes.includes(prefix) ? { ...options, configure } : options,
    ]),
  )
}
