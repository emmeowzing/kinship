import html2canvas from 'html2canvas';

const MAX_DIMENSION = 1920;
const MAX_PIXELS = 2_400_000;
const PREFERRED_SCALE = 1.5;
const DOWNLOAD_URL_LIFETIME_MS = 60_000;
const SVG_LAYOUT_PROPERTIES = ['position', 'top', 'right', 'bottom', 'left', 'inset', 'transform', 'transform-origin'];

/** Keep inline SVG placement in the cloned page but not in the SVG raster payload itself. */
function normalizeSvgPlacement(document: Document, root: HTMLElement): void {
  const stylesheet = document.createElement('style');
  document.head.append(stylesheet);
  const sheet = stylesheet.sheet;
  if (!sheet) return;
  root.querySelectorAll<SVGSVGElement>('svg').forEach((svg, index) => {
    if (svg.parentElement?.closest('svg')) return;
    const properties = SVG_LAYOUT_PROPERTIES.filter(property => svg.style.getPropertyValue(property));
    if (!properties.length) return;
    const marker = String(index);
    svg.setAttribute('data-viewport-export-svg', marker);
    const ruleIndex = sheet.insertRule(`svg[data-viewport-export-svg="${marker}"] {}`, sheet.cssRules.length);
    const rule = sheet.cssRules[ruleIndex] as CSSStyleRule;
    for (const property of properties) {
      rule.style.setProperty(property, svg.style.getPropertyValue(property), 'important');
      svg.style.removeProperty(property);
    }
  });
}

/** Encode only the part of the workspace currently on screen as a local medium-resolution PNG. */
export async function renderViewportPng(root: HTMLElement): Promise<Blob> {
  const win = root.ownerDocument.defaultView;
  if (!win || !root.isConnected) throw new Error('The tree is not ready to export.');

  const bounds = root.getBoundingClientRect();
  const viewport = win.visualViewport;
  const viewportLeft = viewport?.offsetLeft ?? 0;
  const viewportTop = viewport?.offsetTop ?? 0;
  const viewportRight = viewportLeft + (viewport?.width ?? win.innerWidth);
  const viewportBottom = viewportTop + (viewport?.height ?? win.innerHeight);
  const left = Math.max(bounds.left, viewportLeft);
  const top = Math.max(bounds.top, viewportTop);
  const right = Math.min(bounds.right, viewportRight);
  const bottom = Math.min(bounds.bottom, viewportBottom);
  const width = Math.floor(right - left);
  const height = Math.floor(bottom - top);
  if (width <= 0 || height <= 0) throw new Error('No part of the tree is visible to export.');

  const scale = Math.min(PREFERRED_SCALE, MAX_DIMENSION / Math.max(width, height), Math.sqrt(MAX_PIXELS / (width * height)));
  const canvas = await html2canvas(root, {
    x: left - bounds.left,
    y: top - bounds.top,
    width,
    height,
    scale,
    logging: false,
    allowTaint: false,
    useCORS: false,
    imageTimeout: 2500,
    onclone: normalizeSvgPlacement,
    ignoreElements: element => {
      if (element.hasAttribute('data-viewport-export-ignore') || /^(IFRAME|OBJECT|EMBED|VIDEO)$/.test(element.tagName)) return true;
      if (!(element instanceof HTMLImageElement)) return false;
      // Do not introduce image downloads for unfetched/offscreen records or remote content.
      const source = element.currentSrc;
      if (!element.complete || !element.naturalWidth || !source) return true;
      const url = new URL(source, root.ownerDocument.baseURI);
      if (url.protocol !== 'data:' && url.origin !== win.location.origin) return true;
      const rect = element.getBoundingClientRect();
      if (rect.right <= left || rect.bottom <= top || rect.left >= right || rect.top >= bottom) return true;
      return false;
    },
  });

  return await new Promise<Blob>((resolve, reject) => {
    canvas.toBlob(blob => {
      if (blob?.type === 'image/png' && blob.size > 0) resolve(blob);
      else reject(new Error('The browser could not encode this tree view.'));
    }, 'image/png');
  });
}

/** Prompt the normal browser download; the PNG never goes to a server. */
export async function downloadViewportPng(root: HTMLElement, filename = 'kinship-tree.png'): Promise<void> {
  const blob = await renderViewportPng(root);
  const objectUrl = URL.createObjectURL(blob);
  const anchor = root.ownerDocument.createElement('a');
  anchor.href = objectUrl;
  anchor.download = filename;
  anchor.hidden = true;
  root.ownerDocument.body.append(anchor);
  try {
    anchor.click();
  } finally {
    anchor.remove();
    // Keep the URL alive while the browser starts writing the file, including on mobile.
    setTimeout(() => URL.revokeObjectURL(objectUrl), DOWNLOAD_URL_LIFETIME_MS);
  }
}
