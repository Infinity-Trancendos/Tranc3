import { describe, expect, it } from 'vitest'
import { isOwnPageRequest, withInternalSecret, type ProxiedRequest } from './internalSecret'

const request = (site: string | undefined, remoteAddress = '127.0.0.1'): ProxiedRequest => ({
  headers: { 'sec-fetch-site': site },
  socket: { remoteAddress },
})

describe('internal secret on the dev proxy', () => {
  it('trusts only this app, on this machine', () => {
    expect(isOwnPageRequest(request('same-origin'))).toBe(true)
    expect(isOwnPageRequest(request('cross-site'))).toBe(false)
    expect(isOwnPageRequest(request('same-site'))).toBe(false)
    expect(isOwnPageRequest(request(undefined))).toBe(false)
    expect(isOwnPageRequest(request('same-origin', '192.168.1.20'))).toBe(false)
  })

  it('changes only the listed routes, and nothing without a secret', () => {
    const proxy = { '/cache-svc': { target: 'a' }, '/other': { target: 'b' } }
    expect(withInternalSecret(proxy, ['/cache-svc'], undefined)).toBe(proxy)
    const wrapped = withInternalSecret(proxy, ['/cache-svc'], 's')
    expect(wrapped['/cache-svc'].configure).toBeTypeOf('function')
    expect(wrapped['/other'].configure).toBeUndefined()
  })
})
