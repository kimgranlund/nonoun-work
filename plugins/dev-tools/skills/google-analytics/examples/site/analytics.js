// A starter: Google Analytics that loads only after a yes. Change ID, BASE and the events, then run consent.mjs.
(() => {
  const ID = 'G-EXAMPLE123'
  const BASE = 'https://site.example/app/'
  const KEY = 'site-analytics'
  if (!location.href.startsWith(BASE)) return // no measuring in a local copy or a preview

  const path = new URL(BASE).pathname
  const panel = document.querySelector('#analytics-choice')
  const saved = () => { try { return localStorage.getItem(KEY) } catch { return null } }
  let on = false

  function gtag() { window.dataLayer.push(arguments) }

  function start() {
    on = true
    window[`ga-disable-${ID}`] = false // a yes after a no on the same page
    window.dataLayer = window.dataLayer || []
    gtag('consent', 'default', { analytics_storage: 'granted', ad_storage: 'denied', ad_user_data: 'denied', ad_personalization: 'denied' })
    // The cookies stay on this site's path, and the address goes out without its query.
    gtag('set', { cookie_domain: 'none', cookie_path: path, cookie_flags: 'SameSite=Lax;Secure', allow_google_signals: false, page_location: location.origin + location.pathname, page_referrer: '' })
    gtag('js', new Date())
    gtag('config', ID)
    const script = document.createElement('script')
    script.src = `https://www.googletagmanager.com/gtag/js?id=${ID}`
    document.head.append(script)
  }

  function stop() {
    window[`ga-disable-${ID}`] = true
    for (const name of ['_ga', `_ga_${ID.slice(2)}`]) document.cookie = `${name}=; Max-Age=0; Path=${path}; Secure`
    if (on) location.reload()
  }

  function choose(choice) {
    try { localStorage.setItem(KEY, choice) } catch { choice = 'no' } // a choice that cannot be kept is a no
    panel.hidden = true
    if (choice === 'yes') { if (!on) start() } else stop()
  }

  // The only way out for an event: a fixed name, and only parameters from the plan.
  function track(name, params) {
    if (on) gtag('event', name, params)
  }

  document.querySelector('#analytics-yes').onclick = () => choose('yes')
  document.querySelector('#analytics-no').onclick = () => choose('no')
  document.querySelector('#analytics-settings').onclick = () => { panel.hidden = false }
  document.querySelector('#demo')?.addEventListener('click', () => track('demo_start'))
  document.querySelector('#size')?.addEventListener('change', (event) => track('size_choose', { size: event.target.value }))
  document.addEventListener('click', (event) => {
    if (event.target.closest('a[href="guide.html"]')) track('guide_open')
  })

  if (saved() === 'yes') start()
  else if (saved() !== 'no') panel.hidden = false
})()
