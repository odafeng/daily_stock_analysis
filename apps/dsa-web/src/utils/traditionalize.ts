// Runtime Simplified -> Traditional (Taiwan) display conversion.
//
// The WebUI strings and AI-generated report content are authored in Simplified
// Chinese. Rather than maintaining a full i18n catalogue, we convert visible
// text nodes to Traditional Chinese (Taiwan, with phrase localisation) at
// render time. This is display-only: it never touches input/textarea values,
// code/pre blocks, or anything marked [data-no-convert].
import { Converter } from 'opencc-js'

const convert = Converter({ from: 'cn', to: 'twp' })

const SKIP_TAGS = new Set([
  'SCRIPT', 'STYLE', 'NOSCRIPT', 'TEXTAREA', 'INPUT', 'CODE', 'PRE', 'KBD', 'SAMP',
])

const hasCJK = (s: string): boolean => /[一-鿿]/.test(s)

function shouldSkip(el: Element | null): boolean {
  let cur: Element | null = el
  while (cur) {
    if (SKIP_TAGS.has(cur.tagName)) return true
    if (cur.hasAttribute('data-no-convert')) return true
    if (cur.getAttribute('contenteditable') === 'true') return true
    cur = cur.parentElement
  }
  return false
}

function convertTextNode(node: Text): void {
  const value = node.nodeValue
  if (!value || !hasCJK(value)) return
  if (shouldSkip(node.parentElement)) return
  const converted = convert(value)
  // Only write when it actually changes — this keeps the MutationObserver from
  // re-processing our own edits (conversion is stable on already-Traditional text).
  if (converted !== value) node.nodeValue = converted
}

const ATTRS = ['placeholder', 'title', 'aria-label']

function convertAttributes(el: Element): void {
  if (shouldSkip(el)) return
  for (const attr of ATTRS) {
    const val = el.getAttribute(attr)
    if (val && hasCJK(val)) {
      const converted = convert(val)
      if (converted !== val) el.setAttribute(attr, converted)
    }
  }
}

function walk(root: Node): void {
  if (root.nodeType === Node.TEXT_NODE) {
    convertTextNode(root as Text)
    return
  }
  if (root.nodeType !== Node.ELEMENT_NODE && root !== document.body) return

  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT)
  const textNodes: Text[] = []
  let n = walker.nextNode()
  while (n) {
    textNodes.push(n as Text)
    n = walker.nextNode()
  }
  textNodes.forEach(convertTextNode)

  const scope = root as Element
  if (scope.querySelectorAll) {
    convertAttributes(scope)
    scope.querySelectorAll('[placeholder],[title],[aria-label]').forEach(convertAttributes)
  }
}

let installed = false

/** Convert the current DOM to Traditional Chinese and keep new content converted. */
export function installTraditionalizer(): void {
  if (installed) return
  installed = true

  const run = () => walk(document.body)
  run()

  const observer = new MutationObserver((mutations) => {
    for (const m of mutations) {
      if (m.type === 'characterData' && m.target.nodeType === Node.TEXT_NODE) {
        convertTextNode(m.target as Text)
      } else if (m.type === 'attributes' && m.target.nodeType === Node.ELEMENT_NODE) {
        convertAttributes(m.target as Element)
      } else {
        m.addedNodes.forEach((node) => walk(node))
      }
    }
  })

  observer.observe(document.body, {
    childList: true,
    subtree: true,
    characterData: true,
    attributes: true,
    attributeFilter: ATTRS,
  })
}
