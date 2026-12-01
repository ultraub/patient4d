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

/** Padding and border under the node, from its parent up to and including the scroll container. */
function spaceBelow(node: HTMLElement, container: HTMLElement | null): number {
  let total = 0;
  for (let el = node.parentElement; el && el !== document.body; el = el.parentElement) {
    const style = getComputedStyle(el);
    total += parseFloat(style.paddingBottom) + parseFloat(style.borderBottomWidth);
    if (el === container) break;
  }
  return total;
}

/**
 * Height that fills the visible part of the host's scroll area, from where the element starts down to
 * the bottom edge. For hosts whose page scrolls at natural height (WintEHR's chart: a sticky patient
 * header and tab bar above content with no fixed height), where `100%` resolves to nothing.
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
      const offset = node.getBoundingClientRect().top - viewTop + scrolled;
      const next = Math.max(MIN_FILL_HEIGHT, Math.floor(viewHeight - offset - spaceBelow(node, container)));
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
