// A stand-in for Google's library in the browser tests, in the form that the real file has for G-0000000000.
// It does what the tests need: page_view on config, one request per event, two cookies, and requests without
// cookies while consent is denied. A real audit takes Google's own file.
(() => {
  const loaded = 'G-0000000000'
  const settings = { cookie_domain: 'auto', cookie_path: '/', cookie_prefix: '', cookie_flags: '' }
  let configured = false
  let storage = 'granted'
  const write = (name, value) => {
    const base = `${settings.cookie_prefix}${name}=${value}; Max-Age=63072000; Path=${settings.cookie_path}; ${settings.cookie_flags}`
    document.cookie = settings.cookie_domain === 'none' ? base : `${base}; Domain=${settings.cookie_domain === 'auto' ? location.hostname : settings.cookie_domain}`
  }
  const send = (id, name, params = {}) => {
    if (window[`ga-disable-${id}`]) return
    if (storage === 'granted') { write('_ga', 'GA1.1.1.1'); write(`_ga_${id.slice(2)}`, 'GS2.1') }
    const query = new URLSearchParams({ v: '2', tid: id, gcs: storage === 'granted' ? 'G101' : 'G100', dl: settings.page_location ?? location.href, en: name })
    for (const [key, value] of Object.entries(params)) query.set(typeof value === 'number' ? `epn.${key}` : `ep.${key}`, value)
    fetch(`https://www.google-analytics.com/g/collect?${query}`, { method: 'POST', mode: 'no-cors', keepalive: true })
  }
  const run = ([command, first, second]) => {
    if (command === 'consent') storage = second.analytics_storage ?? storage
    if (command === 'set') Object.assign(settings, first)
    if (command === 'config' && first === loaded) { configured = true; send(loaded, 'page_view') }
    if (command === 'event' && configured) send(loaded, first, second)
  }
  const layer = (window.dataLayer = window.dataLayer || [])
  layer.forEach(run)
  layer.push = (...items) => { items.forEach(run); return Array.prototype.push.apply(layer, items) }
})()
