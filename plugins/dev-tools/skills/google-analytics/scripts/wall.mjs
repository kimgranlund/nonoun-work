// The second wall of consent.mjs. Playwright does not see a request that a page sends while it closes, so for that browser
// every other host is this listener: it notes the name of a measuring host and hangs up on all.
import { createServer } from 'node:net'
import { hostIn } from './judge.mjs'

export async function wall() {
  const missed = []
  const listener = createServer((socket) => {
    socket.on('error', () => {}) // a browser that closes may cut the line
    socket.once('data', (bytes) => { const host = hostIn(bytes.toString('latin1')); if (host) missed.push(host); socket.destroy() })
  })
  await new Promise((ready) => listener.listen(0, '127.0.0.1', ready))
  return { missed, port: listener.address().port, close: () => listener.close() }
}
