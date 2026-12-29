// Runs in the page, before its own scripts: finds the controls, reads the page, and notes what leaves no trace in it.
export function inPage(mark) {
  const NATIVE = 'a[href], button, input:not([type=hidden]), select, textarea, summary, [contenteditable]:not([contenteditable=false]), [onclick]';
  const ROLES =
    'button link checkbox switch radio tab menuitem menuitemcheckbox menuitemradio option treeitem combobox textbox searchbox slider spinbutton'.split(' ');
  const PICKER = 'select, input:is([type=date], [type=time], [type=month], [type=week], [type=datetime-local], [type=color])';
  const BUTTONS = '[type=button], [type=submit], [type=reset], [type=image], [type=checkbox], [type=radio], [type=range], [type=file]';
  const TEXT = `input:not(${BUTTONS}), textarea, [contenteditable]:not([contenteditable=false])`;
  // The ways a control says that it is not available.
  const SAYS = /^(aria-|data-)?disabled$|^(aria-)?readonly$|^inert$/;
  // What a library writes while the pointer or the focus is there.
  const PASSING = /data-.*(focus|hover|press)/;

  const up = (el) => el.parentElement ?? el.getRootNode().host;
  const line = (el) => (el ? [el, ...line(up(el))] : []);
  const under = (el) => [...(el.shadowRoot?.children ?? []), ...el.children].filter((child) => child.localName !== 'head');
  const all = (el) => [el, ...under(el).flatMap((child) => all(child))];
  const roleOf = (el) => el.getAttribute('role')?.trim().split(/\s+/)[0];
  const tagOf = (el, skip) =>
    `<${[el.localName, ...[...el.attributes].filter((a) => !skip?.test(a.name)).map((a) => `${a.name}="${a.value}"`)].join(' ')}>`;
  const short = (text) => (text.length > 90 ? `${text.slice(0, 89)}…` : text);
  const shown = (el) => el.checkVisibility({ visibilityProperty: true });
  const active = (root = document) => {
    const el = root.activeElement;
    return el.shadowRoot?.activeElement ? active(el.shadowRoot) : el;
  };
  const pathOf = (el) => line(el).map((e) => (up(e) ? under(up(e)).indexOf(e) : 0)).join('/');

  function find(extra) {
    const everything = all(document.documentElement);
    const listed = everything.filter((el) => el.matches(NATIVE) || ROLES.includes(roleOf(el)) || extra.includes(el));
    const hand = (el) => getComputedStyle(el).cursor === 'pointer';
    const bare = everything.filter(
      (el) =>
        hand(el) &&
        !hand(up(el) ?? document.documentElement) &&
        !line(el).some((e) => e.localName === 'label' || listed.includes(e)) &&
        !listed.some((e) => line(e).includes(el)),
    );
    return everything.filter((el) => listed.includes(el) || bare.includes(el));
  }
  const nameOf = (el) =>
    short(el.getAttribute('aria-label') || el.innerText || el.labels?.[0]?.innerText || '').replace(/\s+/g, ' ');
  const isChosen = (el) =>
    (el.matches('[type=radio]:checked') && 'checked') ||
    (roleOf(el) === 'radio' && el.getAttribute('aria-checked') === 'true' && 'aria-checked') ||
    (el.getAttribute('aria-selected') === 'true' && 'aria-selected') ||
    (el.hasAttribute('aria-current') && el.getAttribute('aria-current') !== 'false' && 'aria-current');
  const signs = (el) =>
    line(el).flatMap((e) => [...e.attributes].filter((a) => SAYS.test(a.name) && a.value !== 'false').map((a) => [e, a.name]));

  let control;
  let armed = false;
  const events = [];
  const note = (text) => armed && events.push(text);

  function read() {
    const places = {};
    const scrolled = {};
    const visit = (el, path) => {
      const own = [...el.childNodes].map((node) => node.data).join('');
      places[path] = [tagOf(el, PASSING), own, el.value, el.checked, el.indeterminate].join('\n');
      if (el.scrollTop || el.scrollLeft) scrolled[path] = `${el.scrollTop} ${el.scrollLeft}`;
      under(el).forEach((child, i) => visit(child, `${path}/${i}`));
    };
    visit(document.documentElement, '0');
    const at = active();
    return {
      places,
      scrolled,
      // A fragment that names nothing leads nowhere.
      url: document.querySelector(':target') ? location.href : location.href.split('#')[0],
      bare: location.href.endsWith('#'),
      focus: pathOf(at),
      focused: short(tagOf(at)),
      near: line(control).includes(at) || line(at).includes(control),
      events: [...events],
    };
  }

  function looks(el) {
    for (const animation of document.getAnimations())
      try {
        animation.finish();
      } catch {} // an endless one
    const other = /cursor|pointer-events|user-select|interactivity/;
    // A closed list does not show its options.
    const drawn = [...line(el), ...all(el)].filter((e) => e.localName !== 'option');
    return JSON.stringify(
      drawn.map((e) =>
        [null, '::before', '::after'].map((pseudo) => {
          const style = getComputedStyle(e, pseudo);
          return [...style].filter((name) => !other.test(name)).map((name) => style.getPropertyValue(name));
        }),
      ),
    );
  }

  const centre = (el) => {
    const box = el.getClientRects()[0];
    return { x: box.x + box.width / 2, y: box.y + box.height / 2, seen: Math.min(box.width, box.height) > 1 };
  };
  const at = (x, y, root = document) => {
    const el = root.elementFromPoint(x, y);
    // Over text alone, a shadow root answers with its host, and in Firefox with nothing.
    return el?.shadowRoot && el.shadowRoot !== root ? (at(x, y, el.shadowRoot) ?? el) : el;
  };

  window.__press = {
    read,
    list(extra) {
      const found = find(extra);
      return {
        hidden: found.filter((el) => !shown(el)).length,
        frames: all(document.documentElement).filter((el) => el.localName === 'iframe').length,
        controls: found.filter(shown).map((el) => ({
          path: pathOf(el),
          role: roleOf(el) ?? el.localName,
          name: nameOf(el),
          tag: short(tagOf(el)),
          kind: el.matches(PICKER) ? 'picker' : el.matches(TEXT) ? 'text' : (roleOf(el) ?? (el.localName === 'input' ? el.type : el.localName)),
          marked: line(el).some((e) => e.matches(mark)),
          says: signs(el).map(([, name]) => name)[0],
          chosen: isChosen(el),
        })),
      };
    },
    /** Takes the same control on this fresh page. */
    take({ path, role, name }) {
      control = all(document.documentElement).find((el) => pathOf(el) === path);
      return Boolean(control) && (roleOf(control) ?? control.localName) === role && nameOf(control) === name;
    },
    /** Where to press: on the control, or on the label of one that is too small to see. */
    aim() {
      control.scrollIntoView({ block: 'center', behavior: 'instant' });
      const spots = [control, ...(control.labels ?? [])].filter(shown).map(centre);
      return spots.find(({ x, y, seen }) => seen && document.elementFromPoint(x, y));
    },
    /** What lies over the control at this place, if anything does. */
    over({ x, y }) {
      const top = at(x, y);
      return [control, ...(control.labels ?? [])].some((el) => line(top).includes(el)) ? undefined : short(tagOf(top));
    },
    focus() {
      control.focus();
      return line(active()).includes(control);
    },
    arm() {
      armed = true;
      // The browser's own answers, which no script can see: the text cursor, a list or a calendar that opens.
      const taken = () => note('the browser takes the press');
      if (control.matches(`${TEXT}, ${PICKER}`)) addEventListener('mousedown', (event) => setTimeout(() => event.defaultPrevented || taken()), true);
      if (control.matches(PICKER)) addEventListener('keydown', taken, true);
    },
    /** Whether the control looks the same when nothing says any more that it is not available. */
    async looksSame() {
      const before = looks(control);
      for (const [el, name] of signs(control)) el.removeAttribute(name);
      for (const el of [...line(control), ...all(control)])
        for (const name of [...el.classList]) if (/disabled/i.test(name)) el.classList.remove(name);
      await new Promise((done) => setTimeout(done, 100));
      return looks(control) === before;
    },
  };

  // Playwright cannot stop these: a download in Chromium, and mailto:, tel: and data:, which make no request.
  const SEEN = ['http:', 'https:', 'javascript:'];
  const leads = (address, how = 'leads to') => note(`${how} ${short(address)} (blocked)`);
  // The elements that follow a link, and no others: a and area in HTML, a in SVG.
  const LINKS = [HTMLAnchorElement, HTMLAreaElement, SVGAElement];
  /** Where a link leads, as { away, follow }, or undefined for anything else. `away`: no request shows it. */
  const linkOf = (el) => {
    if (!LINKS.some((kind) => el instanceof kind)) return;
    const href = el.getAttribute('href') ?? el.getAttributeNS('http://www.w3.org/1999/xlink', 'href');
    if (href === null) return;
    // Chromium leaves the page for an address that cannot be read.
    const { href: address, protocol } = URL.canParse(href, document.baseURI) ? new URL(href, document.baseURI) : { href };
    const saves = el.hasAttribute('download');
    return { away: saves || !SEEN.includes(protocol), follow: () => leads(address, saves ? 'downloads' : undefined) };
  };
  // A link that is not in the page sends its click to nobody.
  for (const { prototype } of LINKS) {
    const { click, dispatchEvent } = prototype;
    const lost = (el) => !el.isConnected && linkOf(el);
    prototype.dispatchEvent = function (event) {
      const link = event.type === 'click' && lost(this);
      if (!link) return dispatchEvent.call(this, event);
      link.follow();
      return true;
    };
    prototype.click = function () {
      const link = lost(this);
      if (link) link.follow();
      else click.call(this);
    };
  }
  // The same without a link: a script that sets the address or opens a window, and a form.
  const outside = (address) => ![...SEEN, 'blob:', 'about:'].includes(new URL(address, document.baseURI).protocol);
  window.navigation?.addEventListener('navigate', (event) => {
    if (!outside(event.destination.url)) return;
    event.preventDefault();
    leads(event.destination.url);
  });
  // Firefox does not name such an address, and does not let it be stopped. A request, which has a name, is reported before this.
  addEventListener('beforeunload', () => setTimeout(() => note('the page is about to be left'), 300));
  const { open } = window;
  window.open = (address, ...rest) => {
    if (!outside(address)) return open.call(window, address, ...rest);
    leads(address);
  };
  // What a click or a submit leads to, as the note to write.
  const exits = {
    click(event) {
      return event.composedPath().map(linkOf).find((link) => link?.away)?.follow;
    },
    submit(event) {
      const action = event.submitter?.getAttribute('formaction') ?? event.target.getAttribute?.('action');
      return outside(action) && (() => leads(action));
    },
  };
  const stop = (event) => {
    if (event.defaultPrevented) return;
    const write = exits[event.type]?.(event);
    if (!write) return;
    event.preventDefault();
    return write;
  };
  for (const type of ['click', 'submit']) addEventListener(type, (event) => stop(event)?.());
  // An event that the page stops on its way never gets here. The page may still prevent it afterwards: then it leads nowhere.
  const halted = (event) => {
    const write = stop(event);
    if (!write) return;
    let prevented = false;
    event.preventDefault = () => void (prevented = true);
    setTimeout(() => prevented || write());
  };
  for (const name of ['stopPropagation', 'stopImmediatePropagation']) {
    const real = Event.prototype[name];
    Event.prototype[name] = function () {
      real.call(this);
      halted(this);
    };
  }
  // From outside, a closed shadow root does not show what was pressed in it. One that stands in the markup is never seen.
  const { attachShadow } = Element.prototype;
  Element.prototype.attachShadow = function (options) {
    const root = attachShadow.call(this, options);
    for (const type of ['click', 'submit']) root.addEventListener(type, halted);
    return root;
  };
  const { set: cancel } = Object.getOwnPropertyDescriptor(Event.prototype, 'cancelBubble');
  Object.defineProperty(Event.prototype, 'cancelBubble', {
    set(value) {
      cancel.call(this, value);
      if (value) halted(this);
    },
  });
  const { submit } = HTMLFormElement.prototype;
  HTMLFormElement.prototype.submit = function () {
    const action = this.getAttribute('action');
    if (outside(action)) leads(action);
    else submit.call(this);
  };
  // The clipboard belongs to the person at this machine.
  const copied = async () => note('writes to the clipboard (blocked)');
  if (window.Clipboard) Object.assign(Clipboard.prototype, { writeText: copied, write: copied }); // not on an insecure address
  const { execCommand } = Document.prototype;
  Document.prototype.execCommand = function (command, ...rest) {
    if (!['copy', 'cut'].includes(command)) return execCommand.call(this, command, ...rest);
    copied();
    return true;
  };
  window.print = () => note('prints (blocked)');
}
