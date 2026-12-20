// Builds an SVG path for a frosting-drip edge: flat band on top, rounded drips hanging below.
// Seeded so every build draws the same drips.
export function dripPath(width = 1440, band = 22, seed = 7): string {
  let s = seed;
  const rand = () => ((s = (s * 16807) % 2147483647) / 2147483647);
  const parts: string[] = [`M0 0H${width}V${band}`];
  let x = width;
  while (x > 0) {
    const gap = 18 + rand() * 46; // flat run between drips
    const w = 18 + rand() * 22; // drip width
    const len = 14 + rand() * 58; // drip length
    const right = Math.max(x - gap, 0);
    parts.push(`L${right.toFixed(1)} ${band}`);
    if (right - w <= 0) break;
    const left = right - w;
    const mid = (right + left) / 2;
    const bottom = band + len;
    // down the right side, round the bottom, back up the left side
    parts.push(
      `C${(right - 2).toFixed(1)} ${band + len * 0.5} ${(right - 1).toFixed(1)} ${bottom.toFixed(1)} ${mid.toFixed(1)} ${bottom.toFixed(1)}`,
      `C${(left + 1).toFixed(1)} ${bottom.toFixed(1)} ${(left + 2).toFixed(1)} ${band + len * 0.5} ${left.toFixed(1)} ${band}`,
    );
    x = left;
  }
  parts.push(`L0 ${band}Z`);
  return parts.join("");
}
