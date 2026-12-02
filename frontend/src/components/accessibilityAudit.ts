export const MINIMUM_TOUCH_TARGET_PX = 48;

export const HIGH_CONTRAST_PALETTE = {
  foreground: '#0F172A',
  background: '#FAFBF9',
} as const;

function parseHexColor(hex: string): [number, number, number] {
  const normalized = hex.trim().replace(/^#/, '');
  if (!/^[0-9a-fA-F]{6}$/.test(normalized)) {
    throw new Error(`Invalid 6-digit hex color: ${hex}`);
  }
  const r = Number.parseInt(normalized.slice(0, 2), 16);
  const g = Number.parseInt(normalized.slice(2, 4), 16);
  const b = Number.parseInt(normalized.slice(4, 6), 16);
  return [r, g, b];
}

function channelToLinear(channel: number): number {
  const srgb = channel / 255;
  return srgb <= 0.03928 ? srgb / 12.92 : ((srgb + 0.055) / 1.055) ** 2.4;
}

/**
 * Computes WCAG 2.1 relative luminance for a 6-digit hex sRGB color.
 */
export function getRelativeLuminance(hex: string): number {
  const [r, g, b] = parseHexColor(hex);
  return (
    0.2126 * channelToLinear(r) +
    0.7152 * channelToLinear(g) +
    0.0722 * channelToLinear(b)
  );
}

/**
 * Computes WCAG 2.1 contrast ratio between two 6-digit hex colors (range 1..21).
 */
export function calculateContrastRatio(foregroundHex: string, backgroundHex: string): number {
  const l1 = getRelativeLuminance(foregroundHex);
  const l2 = getRelativeLuminance(backgroundHex);
  const lighter = Math.max(l1, l2);
  const darker = Math.min(l1, l2);
  return (lighter + 0.05) / (darker + 0.05);
}

export function meetsMinimumTouchTarget(heightPx: number, widthPx = heightPx): boolean {
  return heightPx >= MINIMUM_TOUCH_TARGET_PX && widthPx >= MINIMUM_TOUCH_TARGET_PX;
}

export function getHighContrastToggleAttributes(enabled: boolean) {
  return {
    'aria-pressed': enabled,
    'aria-label': enabled ? 'Disable high-contrast mode' : 'Enable high-contrast mode',
  } as const;
}
