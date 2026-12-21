// The popup owns this one-shot operation. Only the count leaves the main document.
async function countHeadings() {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true })
  if (!Number.isInteger(tab?.id)) throw new Error('No active tab')
  const [response] = await chrome.scripting.executeScript({
    target: { tabId: tab.id },
    func: () => document.querySelectorAll('h1,h2,h3,h4,h5,h6').length,
  })
  const count = response?.result
  if (!Number.isSafeInteger(count) || count < 0) throw new Error('No count')
  return count + (count === 1 ? ' heading' : ' headings') + ' in the main document.'
}

const statusLine = document.querySelector('output')
countHeadings().then(
  text => { statusLine.textContent = text },
  () => { statusLine.textContent = 'Couldn’t read this page. Open a regular webpage and try again.' },
)
