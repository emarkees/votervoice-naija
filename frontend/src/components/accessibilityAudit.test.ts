import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';

import {
  calculateContrastRatio,
  getHighContrastToggleAttributes,
  HIGH_CONTRAST_PALETTE,
  meetsMinimumTouchTarget,
  MINIMUM_TOUCH_TARGET_PX,
} from './accessibilityAudit';

function readProjectSource(relativePath: string): string {
  const candidates = [
    path.resolve(process.cwd(), relativePath),
    path.resolve(process.cwd(), 'frontend', relativePath),
  ];
  for (const candidate of candidates) {
    if (fs.existsSync(candidate)) {
      return fs.readFileSync(candidate, 'utf8');
    }
  }
  throw new Error(`Could not locate source file: ${relativePath}`);
}

describe('Accessibility & High-Contrast Audit (PR 10)', () => {
  it('verifies #0F172A on #FAFBF9 meets >= 7:1 high-contrast ratio (~17.2:1)', () => {
    const ratio = calculateContrastRatio(
      HIGH_CONTRAST_PALETTE.foreground,
      HIGH_CONTRAST_PALETTE.background,
    );
    assert.ok(ratio >= 17.0 && ratio <= 17.5, `Expected ~17.2:1 contrast, got ${ratio.toFixed(2)}`);
    assert.ok(ratio >= 7.0);
    assert.ok(ratio >= 4.5);
  });

  it('exposes accessible toggle attributes for high-contrast mode', () => {
    assert.deepEqual(getHighContrastToggleAttributes(false), {
      'aria-pressed': false,
      'aria-label': 'Enable high-contrast mode',
    });
    assert.deepEqual(getHighContrastToggleAttributes(true), {
      'aria-pressed': true,
      'aria-label': 'Disable high-contrast mode',
    });
  });

  it('validates minimum 48px touch-target dimensions', () => {
    assert.equal(MINIMUM_TOUCH_TARGET_PX, 48);
    assert.equal(meetsMinimumTouchTarget(48, 48), true);
    assert.equal(meetsMinimumTouchTarget(56, 48), true);
    assert.equal(meetsMinimumTouchTarget(40, 48), false);
    assert.equal(meetsMinimumTouchTarget(48, 44), false);
  });

  it('audits PhoneSimulator.tsx and EC30PWDGuidanceModal.tsx for >= 48px touch targets and ARIA semantics', () => {
    const simulatorSource = readProjectSource('src/components/PhoneSimulator.tsx');
    const modalSource = readProjectSource('src/components/EC30PWDGuidanceModal.tsx');
    const cssSource = readProjectSource('src/app/globals.css');

    // No sub-48px min-h-10 buttons remain
    assert.equal(simulatorSource.includes('min-h-10'), false);
    assert.equal(modalSource.includes('min-h-10'), false);

    // Every <button in both components uses min-h-12 or min-h-14
    for (const [name, src] of [
      ['PhoneSimulator.tsx', simulatorSource],
      ['EC30PWDGuidanceModal.tsx', modalSource],
    ] as const) {
      const buttonBlocks = src.split(/<button\b/).slice(1);
      assert.ok(buttonBlocks.length > 0, `Expected buttons in ${name}`);
      for (const block of buttonBlocks) {
        const openingTagSlice = block.slice(0, 750);
        assert.ok(
          openingTagSlice.includes('min-h-12') || openingTagSlice.includes('min-h-14'),
          `Button in ${name} missing >=48px min-h-12/min-h-14 class:\n<button${openingTagSlice.slice(0, 200)}`,
        );
        assert.ok(
          openingTagSlice.includes('min-w-12'),
          `Button in ${name} missing >=48px min-w-12 class:\n<button${openingTagSlice.slice(0, 200)}`,
        );
      }
    }

    // ARIA, focus-trap, mobile tab-grid, & reduced-motion checks
    assert.ok(simulatorSource.includes('aria-live="polite"'));
    assert.ok(simulatorSource.includes('focus-visible:outline'));
    assert.ok(modalSource.includes('role="dialog"'));
    assert.ok(modalSource.includes('aria-modal="true"'));
    assert.ok(modalSource.includes('role="tabpanel"'));
    assert.ok(modalSource.includes('tabIndex={0}'));
    assert.ok(modalSource.includes('filterVisibleFocusableElements'));
    assert.ok(modalSource.includes('id={`ec30pwd-panel-${step.id}`}'));
    assert.ok(modalSource.includes('aria-labelledby={`ec30pwd-tab-${step.id}`}'));
    assert.ok(modalSource.includes('hidden={!isSelected}'));
    assert.ok(modalSource.includes('previousFocusRef'));
    assert.ok(modalSource.includes('}, [isOpen]);'));
    assert.ok(modalSource.includes('onCloseRef'));
    assert.ok(modalSource.includes('getStepTabIndex(selected)'));
    assert.ok(modalSource.includes("event.key === 'Tab'"));
    assert.ok(modalSource.includes('grid-cols-2 sm:grid-cols-5'));
    assert.ok(modalSource.includes('min-h-12 min-w-12 py-2 inline-flex'));
    const pageSource = readProjectSource('src/app/page.tsx');
    assert.ok(pageSource.includes('min-h-12 min-w-12'));
    assert.ok(modalSource.includes('focus-visible:outline'));
    assert.ok(cssSource.includes('prefers-reduced-motion: reduce'));
    assert.ok(cssSource.includes('data-high-contrast="true"'));
  });
});
