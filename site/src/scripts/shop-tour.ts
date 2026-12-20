// Shop tour enhancement: the 3D walk-through, live design preview and order summary.
// Without it the section still works: steps with a still image, and a form that submits to the order page.
import type { DesignOpts, ShopScene } from "./shop/scene";
import type * as PT from "./shop/products";

function canRun3D(): boolean {
  const q = new URLSearchParams(location.search);
  if (q.has("shopstill")) return true;
  if (q.get("3d") === "off") return false;
  const nav = navigator as Navigator & { connection?: { saveData?: boolean }; deviceMemory?: number };
  if (nav.connection?.saveData) return false;
  if (nav.deviceMemory !== undefined && nav.deviceMemory < 4) return false;
  if ((navigator.hardwareConcurrency || 4) < 4) return false;
  try { return !!document.createElement("canvas").getContext("webgl2"); } catch { return false; }
}

const all = (f: HTMLFormElement, name: string) =>
  [...f.querySelectorAll<HTMLInputElement>(`input[name="${name}"]:checked`)].map((i) => i.value);
const one = (f: HTMLFormElement, name: string) => (f.elements.namedItem(name) as RadioNodeList | HTMLInputElement | null)?.value ?? "";
const checked = (f: HTMLFormElement, name: string) => !!(f.elements.namedItem(name) as HTMLInputElement | null)?.checked;
/** Name of the colour a swatch value stands for, from its hidden label */
const colourName = (f: HTMLFormElement, name: string) =>
  f.querySelector<HTMLInputElement>(`input[name="${name}"]:checked`)?.parentElement?.querySelector(".visually-hidden")?.textContent?.toLowerCase() ?? "";
const labelOf = (f: HTMLFormElement, name: string) =>
  f.querySelector<HTMLInputElement>(`input[name="${name}"]:checked`)?.nextElementSibling?.textContent?.toLowerCase() ?? "";
const selectLabel = (f: HTMLFormElement, name: string) => {
  const s = f.elements.namedItem(name) as HTMLSelectElement | null;
  return s ? s.options[s.selectedIndex].text.toLowerCase() : "";
};
const list = (xs: string[]) => (xs.length < 2 ? xs.join("") : xs.slice(0, -1).join(", ") + " and " + xs[xs.length - 1]);

export function readDesign(f: HTMLFormElement): { d: DesignOpts; summary: string } {
  const kind = one(f, "kind") as DesignOpts["kind"];
  if (kind === "cupcakes") {
    const o: PT.CupcakeOpts = {
      count: +one(f, "cc_count"), cake: one(f, "cc_cake") as PT.CupcakeOpts["cake"], frosting: one(f, "cc_frosting"),
      style: one(f, "cc_style") as PT.CupcakeOpts["style"], topping: one(f, "cc_topping") as PT.CupcakeOpts["topping"], liner: one(f, "cc_liner"),
    };
    const top = o.topping === "none" ? "" : `, topped with ${labelOf(f, "cc_topping")}`;
    return { d: { kind, o }, summary: `${o.count} ${selectLabel(f, "cc_cake")} cupcakes with ${colourName(f, "cc_frosting")} frosting piped as a ${labelOf(f, "cc_style")}${top}, in ${colourName(f, "cc_liner")} liners.` };
  }
  if (kind === "pie") {
    const o: PT.PieOpts = { kind: one(f, "pie_kind") as PT.PieOpts["kind"], topping: one(f, "pie_topping") as PT.PieOpts["topping"], crust: one(f, "pie_crust") as PT.PieOpts["crust"], whipped: checked(f, "pie_whipped") };
    const what = o.kind === "cheesecake" ? "cheesecake" : "cream pie";
    return { d: { kind, o }, summary: `A ${labelOf(f, "pie_topping")} ${what} on a ${labelOf(f, "pie_crust")} crust${o.whipped ? " with a whipped cream border" : ""}.` };
  }
  if (kind === "cookies") {
    const kinds = all(f, "ck_kinds") as PT.CookieKind[];
    const names = [...f.querySelectorAll<HTMLInputElement>('input[name="ck_kinds"]:checked')].map((i) => i.nextElementSibling?.textContent?.toLowerCase() ?? "");
    const o: PT.CookieOpts = { kinds, count: +one(f, "ck_count") };
    return { d: { kind, o }, summary: `A box of ${o.count} cookies${names.length ? ": " + list(names) : ""}.` };
  }
  if (kind === "pastries") {
    const kinds = all(f, "px_kinds") as PT.PastryKind[];
    const names = [...f.querySelectorAll<HTMLInputElement>('input[name="px_kinds"]:checked')].map((i) => i.nextElementSibling?.textContent?.toLowerCase() ?? "");
    const o: PT.PastryOpts = { kinds, count: +one(f, "px_count") };
    return { d: { kind, o }, summary: `A box of ${o.count} pastries${names.length ? ": " + list(names) : ""}.` };
  }
  const shape = one(f, "shape") as PT.CakeOpts["shape"];
  const singleOnly = shape === "heart" || shape === "sheet";
  const o: PT.CakeOpts = {
    shape, tiers: singleOnly ? 1 : +one(f, "tiers"), size: +one(f, "size"), frosting: one(f, "frosting"),
    finish: one(f, "finish") as PT.CakeOpts["finish"], drip: one(f, "drip"), border: one(f, "border") as PT.CakeOpts["border"],
    accent: one(f, "accent"), accent2: one(f, "accent2"), decor: one(f, "decor") as PT.CakeOpts["decor"],
    message: (one(f, "message") || "").slice(0, 32), candles: +one(f, "candles"),
    sponge: one(f, "sponge") as PT.CakeOpts["sponge"], filling: one(f, "filling") as PT.CakeOpts["filling"], slice: checked(f, "slice"),
  };
  const tiers = o.tiers > 1 ? `${o.tiers}-tier ` : "";
  const finish = o.finish === "drip" ? `${colourName(f, "frosting")} buttercream with a ${colourName(f, "drip")} drip` : `${o.finish === "smooth" ? "" : labelOf(f, "finish") + " "}${colourName(f, "frosting")} buttercream`;
  const border = o.border === "none" ? "" : `, ${labelOf(f, "border")} border`;
  const decor = o.decor === "none" ? "" : `, ${labelOf(f, "decor")} on top in ${colourName(f, "accent")}${o.decor === "crescent" || o.decor === "flowers" ? " and " + colourName(f, "accent2") : ""}`;
  const msg = o.message.trim() ? `, with “${o.message.trim()}” written on top` : "";
  const candles = o.candles ? `, ${o.candles} candle${o.candles > 1 ? "s" : ""}` : "";
  const sizeTxt = shape === "sheet" ? "sheet cake" : `${o.size}″ ${shape} ${tiers}cake`;
  const summary = `A ${sizeTxt}: ${selectLabel(f, "sponge")} with ${selectLabel(f, "filling")} filling, ${finish}${border}${decor}${msg}${candles}.`;
  return { d: { kind: "cake", o }, summary: summary.replace(/\s+/g, " ") };
}

export function initShopTour() {
  const root = document.querySelector<HTMLElement>("[data-shop]");
  if (!root) return;
  const form = root.querySelector<HTMLFormElement>("[data-design]")!;
  const host = root.querySelector<HTMLElement>("[data-shop-canvas]")!;
  const still = root.querySelector<HTMLImageElement>("[data-shop-still]")!;
  const hint = root.querySelector<HTMLElement>("[data-shop-hint]")!;
  const caseHint = root.querySelector<HTMLElement>("[data-shop-case-hint]")!;
  const focusWrap = root.querySelector<HTMLElement>("[data-shop-focus]")!;
  const focusLabel = root.querySelector<HTMLElement>("[data-shop-focus-label]")!;
  const focusBack = root.querySelector<HTMLButtonElement>("[data-shop-focus-back]")!;
  const steps = [...root.querySelectorAll<HTMLElement>("[data-shop-step]")];
  const summaryEl = root.querySelector<HTMLElement>("[data-summary]")!;
  const summaryField = root.querySelector<HTMLInputElement>("[data-summary-field]")!;
  const candlesOut = root.querySelector<HTMLOutputElement>("[data-candles-out]");
  const q = new URLSearchParams(location.search);
  const shopStill = q.get("shopstill");

  // ---- the form works on its own: panels, dependent options and the summary
  let onDesign: ((d: DesignOpts) => void) | null = null;
  let pending = 0;
  const sync = (rebuild = true) => {
    const kind = one(form, "kind");
    form.querySelectorAll<HTMLElement>("[data-panel]").forEach((p) => {
      const on = p.dataset.panel === kind;
      p.hidden = !on;
      // only the visible panel's fields are submitted
      p.querySelectorAll<HTMLInputElement | HTMLSelectElement>("input, select").forEach((i) => (i.disabled = !on));
    });
    const shape = one(form, "shape");
    const tiersSet = form.querySelector<HTMLElement>("[data-needs-tiers]");
    const single = shape === "heart" || shape === "sheet";
    tiersSet?.classList.toggle("is-disabled", single);
    tiersSet?.querySelectorAll<HTMLInputElement>("input").forEach((i) => (i.disabled = single || kind !== "cake"));
    const dripSet = form.querySelector<HTMLElement>("[data-needs-drip]");
    if (dripSet) dripSet.hidden = one(form, "finish") !== "drip";
    if (candlesOut) candlesOut.value = one(form, "candles") || "0";
    const { d, summary } = readDesign(form);
    summaryEl.textContent = summary;
    summaryField.value = summary;
    if (rebuild && onDesign) {
      cancelAnimationFrame(pending);
      pending = requestAnimationFrame(() => onDesign?.(d));
    }
  };
  let typing = 0;
  form.addEventListener("input", (e) => {
    const t = e.target as HTMLInputElement;
    if (t.name === "message") { clearTimeout(typing); typing = window.setTimeout(() => sync(), 140); return; }
    sync();
  });
  form.addEventListener("change", () => sync());
  sync(false);

  // ---- scroll position → continuous stop index
  const progress = () => {
    const anchor = window.innerHeight * 0.55;
    const centres = steps.map((s, i) => {
      const r = s.getBoundingClientRect();
      // the design step is long: arrive as soon as its top reaches the middle of the screen
      return i === steps.length - 1 ? r.top + window.innerHeight * 0.1 : r.top + r.height / 2;
    });
    if (anchor <= centres[0]) return 0;
    for (let i = 0; i < centres.length - 1; i++) {
      if (anchor < centres[i + 1]) return i + (anchor - centres[i]) / (centres[i + 1] - centres[i]);
    }
    return steps.length - 1;
  };

  // ---- no 3D: swap the still image per step
  const stillFor = (i: number) => `/shop/stop-${Math.round(i)}.webp`;
  let lastStill = 0;
  const updateStill = () => {
    const i = Math.round(progress());
    if (i !== lastStill) { lastStill = i; still.src = stillFor(i); }
  };

  if (!canRun3D()) {
    window.addEventListener("scroll", updateStill, { passive: true });
    updateStill();
    return;
  }

  let raf = 0;
  let focused = false;
  const onScroll = () => {
    if (raf) return;
    raf = requestAnimationFrame(() => {
      raf = 0;
      const t = progress();
      shop?.setProgress(t);
      hint.hidden = t < steps.length - 1.3;
      if (!focused) caseHint.hidden = t < 2.3 || t > 4.7;
    });
  };
  const handleFocus = (label: string | null) => {
    focused = !!label;
    focusLabel.textContent = label ?? "";
    focusWrap.hidden = !label;
    if (focused) caseHint.hidden = true;
    else onScroll();
  };
  let shop: ShopScene | null = null;

  const start = async () => {
    const { createShop } = await import("./shop/scene");
    shop = createShop(host, { still: !!shopStill, onFocus: handleFocus });
    try { await shop.ready; } catch { shop.dispose(); shop = null; return; }
    onDesign = (d) => shop?.setDesign(d);
    shop.setDesign(readDesign(form).d);
    root.classList.add("has-shop-3d");
    document.documentElement.classList.add("has-shop-3d");
    focusBack.addEventListener("click", () => shop?.clearFocus());

    if (shopStill !== null) {
      shop.setProgress(+shopStill);
      shop.renderOnce();
      (window as unknown as { __shopReady: boolean }).__shopReady = true;
      return;
    }

    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll);
    onScroll();

    let visible = false;
    const act = () => shop?.setActive(visible && document.visibilityState === "visible");
    new IntersectionObserver(([e]) => { visible = e.isIntersecting; act(); }).observe(root);
    document.addEventListener("visibilitychange", act);
  };

  if (shopStill !== null) { start(); return; }
  // Build the shop only when the section is about a screen away
  const io = new IntersectionObserver((entries) => {
    if (entries.some((e) => e.isIntersecting)) { io.disconnect(); start(); }
  }, { rootMargin: "100% 0px" });
  io.observe(root);
}
