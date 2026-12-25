import { describe, it } from 'node:test';
import assert from 'node:assert/strict';

import {
  classifyModalKeyDown,
  EC30PWD_DISCLAIMER,
  EC30PWD_GUIDANCE_STEPS,
  EC30PWD_PWD_CONTEXT,
  EC30PWD_SOURCES,
  filterVisibleFocusableElements,
  getNextStepIndex,
  getPreviousStepIndex,
  getStepTabIndex,
  resolveFocusTrapIndex,
} from './EC30PWDGuidanceModal';

describe('EC30PWDGuidanceModal (PR 9)', () => {
  it('contains the exact 5 INEC-grounded voting steps', () => {
    assert.equal(EC30PWD_GUIDANCE_STEPS.length, 5);
    assert.deepEqual(
      EC30PWD_GUIDANCE_STEPS.map((s) => s.id),
      ['accreditation', 'thumbprinting', 'secrecy', 'folding', 'casting'],
    );
    assert.ok(EC30PWD_GUIDANCE_STEPS[0].keyPoints.some((p) => p.includes('BVAS')));
    assert.ok(EC30PWD_GUIDANCE_STEPS[3].summary.toLowerCase().includes('vertically inward'));
  });

  it('includes INEC sources, PWD context, and simplified-guide disclaimer', () => {
    assert.equal(EC30PWD_SOURCES.length, 2);
    assert.ok(EC30PWD_SOURCES[0].url.includes('inecnigeria.org/voters/education'));
    assert.ok(EC30PWD_PWD_CONTEXT.includes('EC30 PWD'));
    assert.ok(EC30PWD_DISCLAIMER.includes('not the official physical EC30 PWD poster'));
  });

  it('bounds step progression between 0 and totalSteps - 1', () => {
    assert.equal(getNextStepIndex(0, 5), 1);
    assert.equal(getNextStepIndex(4, 5), 4);
    assert.equal(getPreviousStepIndex(0), 0);
    assert.equal(getPreviousStepIndex(3), 2);
  });

  it('handles Escape, wrapping ArrowRight/ArrowLeft, Home, and End when a tab is focused', () => {
    assert.deepEqual(classifyModalKeyDown('Escape', 2, 5, false), { action: 'close', nextIndex: 2 });
    assert.deepEqual(classifyModalKeyDown('ArrowRight', 1, 5, true), { action: 'next', nextIndex: 2 });
    // Right Arrow on last tab wraps to first tab (0)
    assert.deepEqual(classifyModalKeyDown('ArrowRight', 4, 5, true), { action: 'next', nextIndex: 0 });
    assert.deepEqual(classifyModalKeyDown('ArrowLeft', 1, 5, true), { action: 'prev', nextIndex: 0 });
    // Left Arrow on first tab wraps to last tab (4)
    assert.deepEqual(classifyModalKeyDown('ArrowLeft', 0, 5, true), { action: 'prev', nextIndex: 4 });
    assert.deepEqual(classifyModalKeyDown('Home', 3, 5, true), { action: 'first', nextIndex: 0 });
    assert.deepEqual(classifyModalKeyDown('End', 1, 5, true), { action: 'last', nextIndex: 4 });
    assert.deepEqual(classifyModalKeyDown('a', 1, 5, true), { action: 'none', nextIndex: 1 });
  });

  it('ignores ArrowLeft, ArrowRight, Home, and End when focus is not on a step tab', () => {
    for (const key of ['ArrowLeft', 'ArrowRight', 'Home', 'End']) {
      assert.deepEqual(classifyModalKeyDown(key, 2, 5, false), { action: 'none', nextIndex: 2 });
    }
  });

  it('excludes elements inside hidden panels from focusable elements', () => {
    const visibleBtn = {
      id: 'close',
      hasAttribute: () => false,
      closest: () => null,
    };
    const hiddenPanel = {
      id: 'hidden-panel',
      hasAttribute: (attr: string) => attr === 'hidden',
      closest: () => null,
    };
    const childInsideHiddenPanel = {
      id: 'hidden-child',
      hasAttribute: () => false,
      closest: (selector: string) => (selector === '[hidden]' ? hiddenPanel : null),
    };

    const result = filterVisibleFocusableElements([visibleBtn, hiddenPanel, childInsideHiddenPanel]);
    assert.deepEqual(result, [visibleBtn]);
  });

  it('wraps Tab and Shift+Tab within the modal focus trap including currentIndex === -1', () => {
    // When focus is outside or unindexed (-1): forward Tab -> first (0), Shift+Tab -> last (7)
    assert.equal(resolveFocusTrapIndex(8, -1, false), 0);
    assert.equal(resolveFocusTrapIndex(8, -1, true), 7);
    // First and last element wrapping
    assert.equal(resolveFocusTrapIndex(8, 7, false), 0);
    assert.equal(resolveFocusTrapIndex(8, 0, true), 7);
    // Middle elements pass through
    assert.equal(resolveFocusTrapIndex(8, 3, false), null);
    assert.equal(resolveFocusTrapIndex(8, 3, true), null);
    assert.equal(resolveFocusTrapIndex(0, 0, false), null);
  });

  it('uses roving tabIndex for step tabs', () => {
    assert.equal(getStepTabIndex(true), 0);
    assert.equal(getStepTabIndex(false), -1);
  });

  it('does not include unsourced priority voting claims', () => {
    assert.equal(EC30PWD_PWD_CONTEXT.toLowerCase().includes('priority voting'), false);
    for (const step of EC30PWD_GUIDANCE_STEPS) {
      assert.equal(step.summary.toLowerCase().includes('priority voting'), false);
      for (const kp of step.keyPoints) {
        assert.equal(kp.toLowerCase().includes('priority voting'), false);
      }
    }
  });
});
