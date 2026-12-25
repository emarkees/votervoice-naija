import { describe, it } from 'node:test';
import assert from 'node:assert/strict';

import {
  buildNextSessionPath,
  canSubmitUssdChoice,
  classifyResponseInputKey,
  detectUssdLanguage,
  isInvalidMenuSelectionResponse,
  resolveUssdSubmissionResult,
  shouldApplyUssdResponse,
  shouldClearSubmittingGuard,
  SIMULATED_CALL_LABEL,
} from './PhoneSimulator';

describe('PhoneSimulator USSD invalid-input recovery and path management', () => {
  it('1. keeps sessionPath clean after an invalid menu selection so the next valid selection succeeds', () => {
    // Level 0: user sends "9" -> backend returns CON Invalid choice.
    const invalidLangAttempt = buildNextSessionPath('', null, '9');
    assert.equal(invalidLangAttempt, '9');

    const invalidLangResult = resolveUssdSubmissionResult(
      '',
      invalidLangAttempt,
      'CON Invalid choice. Select language:\n1. English\n2. Pidgin\n3. Hausa',
    );
    assert.equal(invalidLangResult.status, 'active');
    assert.equal(invalidLangResult.nextSessionPath, '');

    // Next valid language choice "1" should send "1", not "9*1"
    const validLangAttempt = buildNextSessionPath(invalidLangResult.nextSessionPath, null, '1');
    assert.equal(validLangAttempt, '1');

    const validLangResult = resolveUssdSubmissionResult(
      invalidLangResult.nextSessionPath,
      validLangAttempt,
      'CON 1. Polling Rules\n2. 2:30pm Queue Right\n3. BVAS 24hr Rule\n4. PWD Support',
    );
    assert.equal(validLangResult.status, 'active');
    assert.equal(validLangResult.nextSessionPath, '1');

    // Level 1: user sends "9" -> backend returns CON Invalid option.
    const invalidTopicAttempt = buildNextSessionPath(validLangResult.nextSessionPath, null, '9');
    assert.equal(invalidTopicAttempt, '1*9');

    const invalidTopicResult = resolveUssdSubmissionResult(
      validLangResult.nextSessionPath,
      invalidTopicAttempt,
      'CON Invalid option. Please select 1, 2, 3, or 4:',
    );
    assert.equal(invalidTopicResult.status, 'active');
    assert.equal(invalidTopicResult.nextSessionPath, '1');

    // Next valid topic choice "2" should send "1*2", not "1*9*2"
    const validTopicAttempt = buildNextSessionPath(invalidTopicResult.nextSessionPath, null, '2');
    assert.equal(validTopicAttempt, '1*2');
  });

  it('does not misclassify arbitrary responses containing the word invalid', () => {
    assert.equal(
      isInvalidMenuSelectionResponse('CON Invalid choice. Select language:\n1. English'),
      true,
    );
    assert.equal(
      isInvalidMenuSelectionResponse('CON Invalid option. Please select 1, 2, 3, or 4:'),
      true,
    );
    assert.equal(
      isInvalidMenuSelectionResponse('END An invalid ballot is one with multiple thumbprints.'),
      false,
    );
  });

  it('2. reuses the pending session path on network retry without duplicating the choice', () => {
    const firstAttempt = buildNextSessionPath('1', null, '2');
    assert.equal(firstAttempt, '1*2');

    // Network failed before response; pendingSessionPathRef holds "1*2"
    const retryAttempt = buildNextSessionPath('1', firstAttempt, '2');
    assert.equal(retryAttempt, '1*2');
  });

  it('3. updates the cumulative session path on a successful CON response', () => {
    const attempt = buildNextSessionPath('', null, '1');
    const result = resolveUssdSubmissionResult(
      '',
      attempt,
      'CON 1. Polling Rules\n2. 2:30pm Queue Right',
    );
    assert.equal(result.status, 'active');
    assert.equal(result.nextSessionPath, '1');
  });

  it('4. terminates the session on an END response', () => {
    const attempt = buildNextSessionPath('1', null, '2');
    const result = resolveUssdSubmissionResult(
      '1',
      attempt,
      'END Any voter on queue by 2:30pm has statutory right to vote. [INEC Reg 28]',
    );
    assert.equal(result.status, 'ended');
    assert.equal(result.nextSessionPath, '1*2');
  });
});

describe('PhoneSimulator physical keyboard submission and input guards', () => {
  it('5. treats # while response input is focused as submit (not character input)', () => {
    assert.equal(classifyResponseInputKey('#'), 'submit');
  });

  it('6. lets Enter pass through to native form onSubmit without duplicate handling', () => {
    assert.equal(classifyResponseInputKey('Enter'), 'passthrough');
  });

  it('7. lets numeric keys and Backspace pass through for normal input editing', () => {
    for (const digit of ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9']) {
      assert.equal(classifyResponseInputKey(digit), 'passthrough');
    }
    assert.equal(classifyResponseInputKey('Backspace'), 'passthrough');
    assert.equal(classifyResponseInputKey('Escape'), 'end');
  });

  it('8. prevents empty or duplicate in-flight submissions', () => {
    assert.equal(
      canSubmitUssdChoice({
        choice: '',
        sessionId: 'web-123',
        canAcceptInput: true,
        isSubmitting: false,
      }),
      false,
    );
    assert.equal(
      canSubmitUssdChoice({
        choice: '   ',
        sessionId: 'web-123',
        canAcceptInput: true,
        isSubmitting: false,
      }),
      false,
    );
    assert.equal(
      canSubmitUssdChoice({
        choice: '1',
        sessionId: 'web-123',
        canAcceptInput: true,
        isSubmitting: true,
      }),
      false,
    );
    assert.equal(
      canSubmitUssdChoice({
        choice: '1',
        sessionId: null,
        canAcceptInput: true,
        isSubmitting: false,
      }),
      false,
    );
    assert.equal(
      canSubmitUssdChoice({
        choice: '1',
        sessionId: 'web-123',
        canAcceptInput: false,
        isSubmitting: false,
      }),
      false,
    );
    assert.equal(
      canSubmitUssdChoice({
        choice: '1',
        sessionId: 'web-123',
        canAcceptInput: true,
        isSubmitting: false,
      }),
      true,
    );
  });

  it('9. ignores stale in-flight USSD responses after session end or restart', () => {
    // Active session & latest request -> apply
    assert.equal(
      shouldApplyUssdResponse({
        activeSessionId: 'web-1',
        requestSessionId: 'web-1',
        activeRequestId: 2,
        requestId: 2,
      }),
      true,
    );

    // Session ended (activeSessionId === null) -> ignore stale response
    assert.equal(
      shouldApplyUssdResponse({
        activeSessionId: null,
        requestSessionId: 'web-1',
        activeRequestId: 3,
        requestId: 2,
      }),
      false,
    );

    // Session restarted (activeSessionId === 'web-2') -> ignore old session response
    assert.equal(
      shouldApplyUssdResponse({
        activeSessionId: 'web-2',
        requestSessionId: 'web-1',
        activeRequestId: 3,
        requestId: 2,
      }),
      false,
    );
  });

  it('10. prevents a stale request finally block from clearing a newer session submission guard', () => {
    assert.equal(shouldClearSubmittingGuard(3, 2), false);
    assert.equal(shouldClearSubmittingGuard(3, 3), true);
  });

  it('11. labels 0800 audio as simulated and detects USSD screen language', () => {
    assert.ok(SIMULATED_CALL_LABEL.toLowerCase().includes('simulated'));
    assert.ok(SIMULATED_CALL_LABEL.toLowerCase().includes('not a live number'));
    assert.equal(detectUssdLanguage('1*2'), 'en');
    assert.equal(detectUssdLanguage('2*1'), 'pcm');
    assert.equal(detectUssdLanguage('3*4'), 'ha');
  });
});
