import { useCallback, useRef, useState } from 'react';

/** Below this the 3D view is not usable; the host page scrolls instead. */
export const MIN_FILL_HEIGHT = 360;

const scrolls = (el: Element) => /(auto|scroll)/.test(getComputedStyle(el).overflowY);

/**
 * The nearest ancestor that scrolls AND has a height of its own, or null for the window.
 *
 * An `overflow: auto` box whose height comes from its content is not a viewport: measuring
 * against it is circular (its height is whatever we set), and the result collapses to the
 * minimum. WintEHR's chart has exactly such a box around every tab (`flex: 1; overflow: auto`
 * inside a column that is itself content-sized). The test is direct: collapse the node and see
 * whether the candidate shrinks. The change is undone before the browser paints.
 */
function scrollParent(node: HTMLElement): HTMLElement | null {
  const inline = node.style.height;
  node.style.height = '0px';
  try {
    for (let el = node.parentElement; el && el !== document.body && el !== document.documentElement; el = el.parentElement) {
      if (!scrolls(el)) continue;
      const collapsed = el.clientHeight;
      node.style.height = inline;
      const restored = el.clientHeight;
      node.style.height = '0px';
      if (collapsed === restored) return el; // its height does not depend on us
    }
    return null;
  } finally {
    node.style.height = inline;
  }
}

interface HostSpace {
  /** Host padding around the node, from its parent up to and including the scroll container. */
  padding: { top: number; right: number; bottom: number; left: number };
  /** Borders below the node over the same range. */
  borderBottom: number;
}

function hostSpace(node: HTMLElement, container: HTMLElement | null): HostSpace {
  const padding = { top: 0, right: 0, bottom: 0, left: 0 };
  let borderBottom = 0;
  for (let el = node.parentElement; el && el !== document.body; el = el.parentElement) {
    const style = getComputedStyle(el);
    padding.top += parseFloat(style.paddingTop);
    padding.right += parseFloat(style.paddingRight);
    padding.bottom += parseFloat(style.paddingBottom);
    padding.left += parseFloat(style.paddingLeft);
    borderBottom += parseFloat(style.borderBottomWidth);
    if (el === container) break;
  }
  return { padding, borderBottom };
}

/**
 * Height that fills the visible part of the host's scroll area, from where the element starts down to
 * the bottom edge. For hosts whose page scrolls at natural height (WintEHR's chart: a sticky patient
 * header and tab bar above content with no fixed height), where `100%` resolves to nothing.
 *
 * The workspace has its own outer gap, so it also extends over the padding the host puts around
 * every tab (WintEHR: 24px a side) instead of doubling it: always at the sides and bottom, and at
 * the top when nothing of the host's sits above it.
 *
 * The element's offset is measured in scroll-content coordinates, so the result does not depend on
 * how far the page is scrolled. Recomputed when the window or the scroll area resizes.
 */
export function useFillHeight(enabled: boolean): [(node: HTMLDivElement | null) => void, number | null] {
  const [height, setHeight] = useState<number | null>(null);
  const cleanup = useRef<(() => void) | null>(null);

  const ref = useCallback((node: HTMLDivElement | null) => {
    cleanup.current?.();
    cleanup.current = null;
    if (!node || !enabled) return;
    const container = scrollParent(node);
    const measure = () => {
      const viewTop = container ? container.getBoundingClientRect().top + container.clientTop : 0;
      const viewHeight = container ? container.clientHeight : window.innerHeight;
      const scrolled = container ? container.scrollTop : window.scrollY;
      const { padding, borderBottom } = hostSpace(node, container);
      node.style.margin = '';
      // Only the host's padding is above us (no banner or toolbar of its own): take that too.
      const top = Math.abs(node.getBoundingClientRect().top - viewTop + scrolled - padding.top) <= 1 ? padding.top : 0;
      node.style.margin = `${-top}px ${-padding.right}px ${-padding.bottom}px ${-padding.left}px`;
      const offset = node.getBoundingClientRect().top - viewTop + scrolled;
      const next = Math.max(MIN_FILL_HEIGHT, Math.floor(viewHeight - offset - borderBottom));
      setHeight((prev) => (prev === next ? prev : next));
    };
    measure();
    // The host's header may finish rendering after the first frame.
    const frame = requestAnimationFrame(measure);
    const observer = new ResizeObserver(measure);
    if (container) observer.observe(container);
    window.addEventListener('resize', measure);
    cleanup.current = () => {
      cancelAnimationFrame(frame);
      observer.disconnect();
      window.removeEventListener('resize', measure);
    };
  }, [enabled]);

  // No unmount effect: React calls the ref with null on unmount, which cleans up. An effect would
  // also run on StrictMode's simulated unmount and leave the node without listeners.
  return [ref, height];
}
