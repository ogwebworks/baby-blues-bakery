// Hero enhancement. The page is complete without this file: it only adds the live 3D cake,
// the scroll-driven opening and smooth scrolling on devices that can afford them.

const reduceMotion = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

function canRun3D(): boolean {
  const params = new URLSearchParams(location.search);
  if (params.has("still")) return true;
  if (params.get("3d") === "off") return false;
  if (reduceMotion()) return false;
  if (!window.matchMedia("(min-width: 900px) and (hover: hover) and (pointer: fine)").matches) return false;
  const nav = navigator as Navigator & { connection?: { saveData?: boolean }; deviceMemory?: number };
  if (nav.connection?.saveData) return false;
  if (nav.deviceMemory !== undefined && nav.deviceMemory < 4) return false;
  if ((navigator.hardwareConcurrency || 4) < 4) return false;
  try {
    const c = document.createElement("canvas");
    return !!c.getContext("webgl2");
  } catch {
    return false;
  }
}

/** 0 → 1 over [a, b] */
const span = (p: number, a: number, b: number) => Math.min(Math.max((p - a) / (b - a), 0), 1);

export function initHero() {
  const hero = document.querySelector<HTMLElement>("[data-hero]");
  const canvasHost = document.querySelector<HTMLElement>("[data-hero-canvas]");
  if (!hero || !canvasHost) return;

  const params = new URLSearchParams(location.search);
  const still = params.get("still"); // "closed" | "open": renders one frame for the fallback images

  if (!canRun3D()) return;

  const start = async () => {
    const [{ createCake }, { gsap }, { ScrollTrigger }] = await Promise.all([
      import("./cake-scene"),
      import("gsap"),
      import("gsap/ScrollTrigger"),
    ]);

    if (still) {
      document.documentElement.classList.add("has-3d", "is-still");
      createCake(canvasHost, { still: true, open: still === "open" ? 1 : 0, angle: still === "open" ? 0 : -0.5 });
      (window as unknown as { __cakeReady: boolean }).__cakeReady = true;
      return;
    }

    gsap.registerPlugin(ScrollTrigger);
    const cake = createCake(canvasHost);
    document.documentElement.classList.add("has-3d", "js-scroll");

    // Labels follow their anchors on the model
    const labelEls = new Map<string, HTMLElement>();
    hero.querySelectorAll<HTMLElement>("[data-label]").forEach((el) => labelEls.set(el.dataset.label!, el));
    cake.onLabels((pts) => {
      for (const p of pts) {
        const el = labelEls.get(p.id);
        if (!el) continue;
        el.style.transform = `translate(${p.x.toFixed(1)}px, ${p.y.toFixed(1)}px) translateY(-50%)`;
        el.toggleAttribute("data-on", p.visible);
      }
    });

    // Smooth scrolling, driven from GSAP's ticker so ScrollTrigger and Lenis agree on every frame
    const { default: Lenis } = await import("lenis");
    const lenis = new Lenis({ lerp: 0.12, wheelMultiplier: 0.9 });
    lenis.on("scroll", ScrollTrigger.update);
    gsap.ticker.add((t) => lenis.raf(t * 1000));
    gsap.ticker.lagSmoothing(0);

    const title = hero.querySelector<HTMLElement>("[data-hero-title]");
    const story = hero.querySelector<HTMLElement>("[data-hero-story]");
    const intro = hero.querySelector<HTMLElement>(".hero__intro");
    const side = hero.querySelector<HTMLElement>(".hero__side");

    // Scroll story: open (10–42%), hold with the story panel (42–72%), close (72–95%)
    ScrollTrigger.create({
      trigger: hero,
      start: "top top",
      end: "bottom bottom",
      scrub: true,
      onUpdate(self) {
        const p = self.progress;
        const open = span(p, 0.1, 0.42) - span(p, 0.72, 0.95);
        cake.setOpen(open);
        const storyIn = span(p, 0.42, 0.5) - span(p, 0.66, 0.74);
        if (story) {
          story.style.opacity = String(storyIn);
          story.style.visibility = storyIn > 0.01 ? "visible" : "hidden";
          story.style.translate = `0 ${(1 - storyIn) * 16}px`;
        }
        if (title) title.style.transform = `translateY(${-open * 18}px) scale(${1 - open * 0.06})`;
        if (side) side.style.opacity = String(1 - span(p, 0.3, 0.4) + span(p, 0.78, 0.88)); // hand the corner to the story panel
        if (intro) intro.style.opacity = String(1 - open * 0.15);
      },
    });

    // Only render while the hero is on screen and the tab is visible
    let onScreen = true;
    const sync = () => cake.setActive(onScreen && document.visibilityState === "visible");
    new IntersectionObserver(([entry]) => { onScreen = entry.isIntersecting; sync(); }, { rootMargin: "100px" }).observe(hero);
    document.addEventListener("visibilitychange", sync);
    sync();

    // Magnetic primary button
    hero.querySelectorAll<HTMLElement>("[data-magnetic]").forEach((btn) => {
      btn.addEventListener("pointermove", (e) => {
        const r = btn.getBoundingClientRect();
        const dx = (e.clientX - (r.left + r.width / 2)) / r.width;
        const dy = (e.clientY - (r.top + r.height / 2)) / r.height;
        btn.style.translate = `${dx * 8}px ${dy * 6}px`;
      });
      btn.addEventListener("pointerleave", () => (btn.style.translate = ""));
    });
  };

  // Wait until the page has painted and the browser is idle, so the 3D never competes with the first view
  const idle = (cb: () => void) =>
    "requestIdleCallback" in window ? (window as Window).requestIdleCallback(cb, { timeout: 2500 }) : setTimeout(cb, 1200);
  if (still) start();
  else if (document.readyState === "complete") idle(start);
  else window.addEventListener("load", () => idle(start), { once: true });
}
