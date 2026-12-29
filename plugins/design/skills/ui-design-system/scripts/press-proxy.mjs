// The net below the page: a proxy for one visit. It passes everything on until `block()`, and afterwards refuses.
import { createServer, request as send } from 'node:http';
import { connect } from 'node:net';

const TLS = 0x16; // the first byte of an encrypted connection

/** `ask` hears of every request, `reach` of every connection whose content the proxy cannot read. */
export async function openProxy(ask, reach) {
  let blocked = false;
  const refused = [];
  const arrived = new Set();
  /** The names under which a request can be known here: of an encrypted one only the host. */
  const namesOf = (address) => [new URL(address).host, new URL(address).href.split('#')[0]];
  const sockets = new Set();
  const keep = (socket) => {
    sockets.add(socket.on('error', () => {}).on('close', () => sockets.delete(socket)));
    return socket;
  };

  const proxy = createServer((request, response) => {
    ask(request.method, request.url);
    arrived.add(request.url);
    if (blocked) {
      refused.push(request.url);
      // "No content": the browser stays on the page.
      return response.writeHead(204).end();
    }
    const onward = send(request.url, { method: request.method, headers: request.rawHeaders, agent: false }, (answer) => {
      response.writeHead(answer.statusCode, answer.statusMessage, answer.rawHeaders);
      answer.pipe(response);
    });
    onward.on('error', () => response.destroy());
    response.on('close', () => onward.destroy());
    request.pipe(onward);
  });

  /** Joins the browser with the server. `hello` goes to the side that waits for it. */
  const join = (browser, { hostname, port }, head, hello) => {
    keep(browser);
    const server = keep(connect(port || 80, hostname.replace(/^\[|\]$/g, ''), () => hello(server)));
    let encrypted;
    const pass = (data) => {
      encrypted ??= data[0] === TLS;
      if (!blocked) server.write(data);
      // Closing the connection would make a page react by itself, so what it sends is dropped. An encrypted one may
      // carry requests, and they need an end: the browser then connects anew, and is refused.
      else if (encrypted) browser.destroy();
    };
    if (head.length) pass(head);
    browser.on('data', pass);
    server.pipe(browser);
    // Node keeps the socket of a proxy half open when the browser has left.
    browser.on('end', () => server.destroy());
    server.on('close', () => browser.destroy());
  };
  proxy.on('connect', ({ url }, browser, head) => {
    // As in an address: without the port of https.
    const { host } = new URL(`https://${url}`);
    reach(host);
    arrived.add(host);
    if (!blocked) return join(browser, new URL(`http://${url}`), head, () => browser.write('HTTP/1.1 200 OK\r\n\r\n'));
    refused.push(host);
    browser.destroy();
  });
  // WebKit asks for a plain WebSocket like this.
  proxy.on('upgrade', ({ method, url, rawHeaders }, browser, head) => {
    const address = new URL(url);
    reach(address.host);
    if (blocked) return browser.destroy();
    const lines = rawHeaders.map((text, i) => text + (i % 2 ? '\r\n' : ': ')).join('');
    join(browser, address, head, (server) => server.write(`${method} ${address.pathname}${address.search} HTTP/1.1\r\n${lines}\r\n`));
  });
  await new Promise((ready) => proxy.listen(0, '127.0.0.1', ready));

  return {
    address: `http://127.0.0.1:${proxy.address().port}`,
    block: () => void (blocked = true),
    /** Whether the request for this address came here. */
    saw: (address) => namesOf(address).some((name) => arrived.has(name)),
    /** Whether a download was refused here. Each refusal counts once. */
    held(address) {
      const at = refused.findIndex((one) => namesOf(address).includes(one));
      return at >= 0 && refused.splice(at, 1).length > 0;
    },
    close() {
      proxy.close();
      proxy.closeAllConnections();
      for (const socket of sockets) socket.destroy();
    },
  };
}
