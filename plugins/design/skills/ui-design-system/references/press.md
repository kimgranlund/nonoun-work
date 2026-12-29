# Press every control

`scripts/press.mjs` finds the controls of a page, activates each one by pointer and by keyboard, and reports those where nothing happens. It changes neither the page nor the project.

**A reaction is no proof of the right reaction.** The command sees that something changed, not that it was the right thing. Read what each control did, and test the behaviour itself with the product's own tests.

Contents: [Run it](#run-it) · [Use the list you have](#use-the-list-you-have) · [Read the report](#read-the-report) · [Mark an illustration](#mark-an-illustration) · [How it presses](#how-it-presses) · [What is blocked](#what-is-blocked) · [What it does not see](#what-it-does-not-see)

Look first at what the project has. A test of its own that already uses the controls stays in charge: run it, and use this command for the controls it leaves out.

## Run it

Run it in the project. `<skill>` is the folder of this skill. Playwright 1.49 or later and its browser come from the project; name another folder with `--playwright`.

```sh
node <skill>/scripts/press.mjs guide.html http://localhost:5173/guide/forms
```

Each argument is an address: a URL, or a file relative to the current folder. No list is needed. It opens the page afresh for every control and input, four at a time, so count on one to three seconds for each control.

| Option | Meaning |
|---|---|
| `--engine firefox` or `webkit` | Another browser. The default is `chromium` |
| `--width 600` | The width of the page. The default is 1280 |
| `--mark .drawn` | The selector that marks an illustration. The default is `[data-illustration]` |
| `--wait 3000` | How many milliseconds to wait for a reaction. The default is 1000 |
| `--timeout 10000` | Waits longer for a slow page. The default is 5000 |

## Use the list you have

If the project keeps [a list for `drift.mjs`](drift.md#keep-a-list), give that file instead of an address:

```sh
node <skill>/scripts/press.mjs design/drift.json
```

It opens each guide page of the list, after the steps under `do`, and looks for controls there as on any page. The controls that the list names are pressed too, also when nothing in the page says that they are controls. One that is not there is reported as not tried. The product's pages are not opened: give their addresses for that.

The steps run before anything is blocked. States of the list are not opened.

## Read the report

```text
guide.html
  nothing changed   1. button "Show" <button id="show">, pointer and keyboard
  refuses           2. button "Undo" <button id="undo" disabled="">, pointer and keyboard: disabled, and it looks the same without that
  illustration only 5. button "Send" <button id="drawn">, pointer and keyboard: marked in the page
```

Each control has a result for each input. A control that works by pointer and not by keyboard has two lines.

| Line | Meaning |
|---|---|
| `nothing changed` | The control was pressed, and nothing followed. A reason is given if the press could not reach it: something lies over it, or it does not take the focus. `or a request to` a host means: the page keeps asking that host by itself, over connections that the command cannot read, so try this control by hand |
| `refuses` | It looks available but refuses: it says that it is disabled, read-only or inert, and looks the same without that |
| `not tried` | The page or the control could not be opened, and why |
| `no verdict` | Nothing followed, and that can be right: it says that it is disabled and it shows, it is chosen already, or it is out of sight until it has the focus |
| `illustration only` | Nothing followed, and [a mark in the page](#mark-an-illustration) says that it is a picture of a control |
| `reacted` | Something followed, and what it was |

| Exit | Meaning |
|---|---|
| 0 | No line says `nothing changed`, `refuses` or `not tried` |
| 1 | At least one does |
| 2 | A wrong argument or list, no Playwright, no browser, or a crash. Take nothing from it |

The report ends with what was not looked at. Repeat that when you pass the result on.

## Mark an illustration

A guide may show a control that is only a picture. Say so in the page, on the control or on anything around it:

```html
<p data-illustration><button>Send</button></p>
```

If the project has a mark of its own, name it with `--mark`. Tell the reader as well, in words. Do not add a mark to turn a dead control green: ask the person who owns the guide whether it should work. A marked control that reacts is reported as `reacted`, with a note.

## How it presses

- **Controls** are links, buttons, fields, `summary`, editable text, elements with `onclick` or the role of a widget, and elements that show a hand cursor and neither hold a control nor stand in one. Open shadow roots are searched too.
- **Before** the press the pointer is on the control, or the control has the focus. What that alone changes is no reaction. Neither is the focus that a press puts on the control, nor what the page changes by itself: a clock, a counter, a regular request.
- **After** it, the command compares the page, its address, the focus, the accessibility tree and the scroll position. The page is every element with its attributes, text, value and checked state. If a text changes by itself, only the structure of the accessibility tree is compared, and if that changes by itself too, the tree is left out. The report says so. Attributes in which a library notes the pointer or the focus, such as `data-pressed`, do not count.
- **By pointer** it clicks the middle. It drags a slider.
- **By keyboard** it gives the control the focus and tries the keys of its kind until something follows: Enter and Space for a button, Enter for a link, Space for a checkbox, arrow keys for a slider, a list or a radio button, and a digit in a text field. The report names the key.
- **Selects, dates and colours** open a list or a calendar that belongs to the browser and leaves no trace in the page. They count as reacted if the press arrives.
- **A link to `#`**, or to a name that is not in the page, is no reaction. Use `#top` for a link that leads to the top.

## What is blocked

Two things block. Inside the page, the command stops what it knows. Below it, everything that the page sends goes through a proxy of the command's own, which refuses it from the press on, whatever started it.

| Browser | From the press on |
|---|---|
| Chromium, Firefox | No request reaches a server, also not over WebRTC or WebTransport |
| WebKit, a file or an address of another machine | The same for all that goes through the proxy. WebRTC and WebTransport are stopped inside the page. One way is open: WebTransport from a worker that ran before the press. It gets out, and nothing in the report tells it |
| WebKit, an address of this machine (`localhost`, `127.0.0.1`, `[::1]`, or its address in your network) | WebKit does not keep to a proxy here, so only the blocks inside the page hold. A download can reach the server when a script clicks a link with an event that does not bubble or cannot be prevented, and from a closed shadow root in the markup. So can what a worker sends over an open WebSocket, and a request from a shared worker: it reaches the server, and the control reads `nothing changed`. The report says so at its top |

The top line does not come from a list of addresses. It is there if the page's own request did not arrive at the proxy. WebKit sends a host name through the proxy, also one that stands for this machine, except `localhost`.

WebRTC never connects while the command runs, also not before the press: Chromium and Firefox are started without it, and in WebKit it is stopped inside the page. WebTransport was measured with a server that counts datagrams: in Chromium and Firefox none arrived, and in WebKit only those of a worker.

The list is closed: page changes, downloads, web requests, WebSockets and WebRTC. Any other way to a server was not looked at, and the report says so at its end.

These are stopped: a link in HTML or SVG to another page, a form, a request, a new WebSocket or a message over an open one, a WebRTC or WebTransport connection, a download, `mailto:` or `tel:` from a link, a form or a script, printing, writing to the clipboard, and going back in the history. Each is reported as a reaction, with its address if it has one, and ends with `(blocked)`. Of an encrypted connection, and of a WebSocket that a worker opens, only the host is known.

Where that end is missing, nothing was blocked. In Firefox and WebKit that is so for `mailto:` and `tel:` when a script clicks the link with an event that does not bubble or cannot be prevented, and in Firefox when [a script sets the address](#what-it-does-not-see). No server is asked for these.

A line with `NOT blocked` tells of a download that got out: the browser reports it, and nothing refused it. The same is said behind another reaction. It is known only in WebKit, for a download from an address of this machine.

A window, a message box, a full screen, a page that closes itself and a file that the page makes itself are reported without `(blocked)`: they did happen, and sent nothing. Connections that are open at the press stay open, so that the page does not react to their end; what it sends over them is dropped. Every try starts from a fresh page with empty storage, so no control changes the next one. Loading the page is not blocked, so do not point the command at a page where opening it already does something.

## What it does not see

- Whether the reaction was the right one.
- A `label` that shows a switch over a hidden checkbox. The checkbox counts as hidden, and a label is not a control.
- Hidden controls, and what appears only after a press or a hover. The report counts the hidden ones. Open them with `do` in a list.
- Controls in an `iframe`: open that page by its own address. Closed shadow roots.
- A control with no native element, no role, no `onclick` and no hand cursor, unless a list names it.
- Whether the Tab key reaches a control. It is given the focus directly. An option whose list keeps the focus is reported as not taking it.
- A page that is reached only through a proxy of your network. The command connects to the address directly.
- What only the browser shows: a sheet to share something, or a dialog to save a file. It reads as `nothing changed`. So does `window.close()` in Chromium and WebKit, which do not let the page do it.
- WebRTC in a window that the press opens, and in Chromium and WebKit WebTransport in a worker. The report names the window, and for the worker it reads `nothing changed`.
- Touch, a long press, a double click, a right click, and keys other than those above.
- Other themes and widths.
- In Firefox, where a script leads that sets the address to `mailto:` or `tel:`. The report says only that the page is about to be left, and it is not stopped there.
- A handler that stops a click or a submit on its way and then ends with `return false`. If the link or form leads to a download or to `mailto:`, the report says that it leads there, although the page prevented it.
- In WebKit, a download from an address of this machine that gets past the block, if the server answers later than `--wait`, or later than 0.3 s after another reaction.
- An `area` of an image map as a control of its own, in Chromium and WebKit.
- A change drawn on a `canvas`, in a video or as sound only. It reads as `nothing changed`.
- A change inside `head` only, such as a new style sheet or title. It reads as `nothing changed`.
- A change that is over within 50 ms, or that comes later than `--wait`.
- A short effect of the press itself, such as a ripple that adds an element. It reads as `reacted`.
- Whether a control that does nothing says so somewhere else on the page.
