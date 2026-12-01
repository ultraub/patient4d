import { useEffect, useLayoutEffect, useRef } from 'react';

/** Marks a scroll container whose visible part should end on a whole item. */
export const SNAP_LIST = { 'data-snap-list': '' } as const;
/** Marks one item of a snapped list. */
export const SNAP_ITEM = { 'data-snap-item': '' } as const;

interface Measure {
  available: number;
  fits: boolean;
  /** Bottom edge of each item, from the top of the list's content. */
  bottoms: number[];
}

function measure(list: HTMLElement): Measure {
  const box = list.getBoundingClientRect();
  const top = box.top + list.clientTop - list.scrollTop;
  const bottoms = [...list.querySelectorAll<HTMLElement>('[data-snap-item]')].map((item) => Math.ceil(item.getBoundingClientRect().bottom - top));
  return { available: list.clientHeight, fits: list.scrollHeight <= list.clientHeight + 1, bottoms };
}

/** Largest item bottom that fits in `space`, or 0. */
const fitting = (bottoms: number[], space: number) => bottoms.reduce((cut, b) => (b <= space && b > cut ? b : cut), 0);

/** Fades the bottom of a list that cannot show even one whole item, so the cut reads as "more below". */
const FADE = 'linear-gradient(to bottom, #000 calc(100% - 32px), transparent)';
function setFade(list: HTMLElement, on: boolean) {
  list.style.maskImage = on ? FADE : '';
  list.style.setProperty('-webkit-mask-image', on ? FADE : '');
}

/**
 * The list's own inline flex (from its style prop), saved before layout first overrides it.
 * Layout must put this back, not clear it: React does not re-apply an unchanged style prop,
 * so a cleared `flex: 1` would turn a flexible list into a content-sized one for good.
 */
const ownFlex = (list: HTMLElement) => (list.dataset.snapFlex ??= list.style.flex);

function setHeight(list: HTMLElement, height: number) {
  ownFlex(list);
  list.style.flex = '0 0 auto';
  list.style.height = `${height}px`;
}

/**
 * Lays out every snapped list inside `root` so none shows a cut-off item:
 * each list ends directly below the last item it can show whole.
 *
 * Lists that size to their content (no flex-grow) are snapped first; a list
 * capped by its card's maxHeight may grow past the cap to show its first item.
 * A flexible list (flex-grow) gets the space left; if that cannot hold even
 * its first item, the content-sized lists give up rows, last list first,
 * down to one item each. If it still cannot, its bottom fades out instead of ending in a hard cut.
 */
function layout(root: HTMLElement) {
  const lists = [...root.querySelectorAll<HTMLElement>('[data-snap-list]')];
  const scroll = lists.map((list) => list.scrollTop);
  for (const list of lists) {
    list.style.height = '';
    list.style.flex = ownFlex(list);
    setFade(list, false);
    if (list.parentElement) list.parentElement.style.maxHeight = '';
  }
  const fixed = lists.filter((list) => getComputedStyle(list).flexGrow === '0');
  const flexible = lists.filter((list) => !fixed.includes(list));

  for (const list of fixed) {
    const m = measure(list);
    if (m.fits || !m.bottoms.length) continue;
    let cut = fitting(m.bottoms, m.available);
    const card = list.parentElement;
    if (!cut && card && getComputedStyle(card).maxHeight !== 'none') {
      card.style.maxHeight = 'none';
      cut = m.bottoms[0];
    }
    if (cut) setHeight(list, cut);
  }

  for (const list of flexible) {
    let m = measure(list);
    if (!m.fits && m.bottoms.length && !fitting(m.bottoms, m.available)) {
      for (const donor of [...fixed].reverse()) {
        const deficit = m.bottoms[0] - m.available;
        if (deficit <= 0) break;
        const d = measure(donor);
        const target = fitting(d.bottoms, d.available - deficit) || d.bottoms[0];
        if (target && target < d.available) setHeight(donor, target);
        m = measure(list);
      }
    }
    if (m.fits || !m.bottoms.length) continue;
    const cut = fitting(m.bottoms, m.available);
    if (cut) setHeight(list, cut);
    else setFade(list, true);
  }

  lists.forEach((list, i) => { list.scrollTop = scroll[i]; });
}

/**
 * Attach the returned ref to a panel's root element (one whose size the page
 * layout decides). Mark scroll containers with SNAP_LIST and their items with
 * SNAP_ITEM. Re-lays out on every render and whenever the panel resizes.
 */
export function useSnapLists<T extends HTMLElement>() {
  const ref = useRef<T>(null);
  useLayoutEffect(() => { if (ref.current) layout(ref.current); });
  useEffect(() => {
    const root = ref.current;
    if (!root) return;
    // Items change height without the panel resizing (web fonts arriving, text reflowing),
    // so watch them too. Items added on later renders are picked up on the next run.
    let frame = 0;
    const observer = new ResizeObserver(() => {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(run);
    });
    function run() {
      layout(root!);
      root!.querySelectorAll('[data-snap-item]').forEach((item) => observer.observe(item));
    }
    observer.observe(root);
    run();
    window.addEventListener('resize', run);
    document.fonts?.addEventListener('loadingdone', run);
    void document.fonts?.ready.then(run);
    return () => {
      cancelAnimationFrame(frame);
      observer.disconnect();
      window.removeEventListener('resize', run);
      document.fonts?.removeEventListener('loadingdone', run);
    };
  }, []);
  return ref;
}
