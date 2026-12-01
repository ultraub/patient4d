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

type Sides = { top: number; right: number; bottom: number; left: number };

interface HostSpace {
  /** Host padding the node may extend over without being clipped (see hostSpace). */
  bleed: Sides;
  /** All host padding above the node, up to and including the scroll container. */
  paddingTop: number;
  /** Padding and borders below the node, up to and including the scroll container, less `bleed.bottom`. */
  below: number;
}

const clips = (style: CSSStyleDeclaration) => style.overflowX !== 'visible' || style.overflowY !== 'visible';

/**
 * Padding the host puts around the node, from its parent up to the scroll container.
 *
 * Only padding inside every clipping box can be bled into: a box with overflow other than visible
 * cuts off whatever a negative margin pushes past its edges, and a content-sized one also clips the
 * bottom (a negative bottom margin shortens its content). So the bleed stops at the first clipping
 * ancestor, and takes that ancestor's own padding only when it is the scroll container, whose
 * height is its own. WintEHR wraps each tab in `overflow: auto` inside its padded box, so there it
 * bleeds nothing and nothing is cut off.
 */
function hostSpace(node: HTMLElement, container: HTMLElement | null): HostSpace {
  const bleed: Sides = { top: 0, right: 0, bottom: 0, left: 0 };
  let paddingTop = 0;
  let below = 0;
  let open = true;
  for (let el = node.parentElement; el && el !== document.body; el = el.parentElement) {
    const style = getComputedStyle(el);
    const pad: Sides = {
      top: parseFloat(style.paddingTop),
      right: parseFloat(style.paddingRight),
      bottom: parseFloat(style.paddingBottom),
      left: parseFloat(style.paddingLeft),
    };
    const clipping = clips(style);
    if (open && (!clipping || el === container)) {
      bleed.top += pad.top;
      bleed.right += pad.right;
      bleed.bottom += pad.bottom;
      bleed.left += pad.left;
    } else {
      below += pad.bottom;
    }
    if (clipping) open = false;
    paddingTop += pad.top;
    below += parseFloat(style.borderBottomWidth);
    if (el === container) break;
  }
  return { bleed, paddingTop, below };
}

/**
 * Height that fills the visible part of the host's scroll area, from where the element starts down to
 * the bottom edge. For hosts whose page scrolls at natural height (WintEHR's chart: a sticky patient
 * header and tab bar above content with no fixed height), where `100%` resolves to nothing.
 *
 * The workspace has its own outer gap, so where it safely can it extends over the host's padding
 * instead of doubling it (never past a clipping box: see hostSpace); at the top only when nothing
 * of the host's sits above it.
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
      const { bleed, paddingTop, below } = hostSpace(node, container);
      node.style.margin = '';
      // Only the host's padding is above us (no banner or toolbar of its own): take that too.
      const top = Math.abs(node.getBoundingClientRect().top - viewTop + scrolled - paddingTop) <= 1 ? bleed.top : 0;
      node.style.margin = `${-top}px ${-bleed.right}px ${-bleed.bottom}px ${-bleed.left}px`;
      const offset = node.getBoundingClientRect().top - viewTop + scrolled;
      const next = Math.max(MIN_FILL_HEIGHT, Math.floor(viewHeight - offset - below));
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
