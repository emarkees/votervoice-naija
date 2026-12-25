'use client';

import { useEffect, useRef, useState, type FormEvent, type KeyboardEvent } from 'react';
import { Phone, PhoneOff, Volume2, ShieldCheck, Eye, Contrast } from 'lucide-react';
import EC30PWDGuidanceModal from './EC30PWDGuidanceModal';
import { getHighContrastToggleAttributes } from './accessibilityAudit';
import {
  createVoicePlaybackController,
  resolveVoicePrompt,
  type VoicePlaybackController,
  type VoicePlaybackState,
} from './voiceAudioEngine';

type UssdStatus = 'idle' | 'connecting' | 'active' | 'ended' | 'error';

interface UssdState {
  status: UssdStatus;
  screenText: string;
}

const SERVICE_CODE = '*384*24#';
export const SIMULATED_CALL_LABEL = 'Simulated 0800 call (demo, not a live number)';
// This is synthetic simulator data, never a real caller's phone number.
const SIMULATOR_PHONE_NUMBER = '+2348000000000';
const REQUEST_TIMEOUT_MS = 15000;

export function detectUssdLanguage(sessionPath: string): 'en' | 'pcm' | 'ha' {
  if (sessionPath.startsWith('2')) return 'pcm';
  if (sessionPath.startsWith('3')) return 'ha';
  return 'en';
}

export function isInvalidMenuSelectionResponse(responseText: string): boolean {
  return (
    responseText.startsWith('CON Invalid choice.') ||
    responseText.startsWith('CON Invalid option.')
  );
}

export function buildNextSessionPath(
  currentSessionPath: string,
  pendingSessionPath: string | null,
  choice: string,
): string {
  return pendingSessionPath ?? (currentSessionPath ? `${currentSessionPath}*${choice}` : choice);
}

export function resolveUssdSubmissionResult(
  currentSessionPath: string,
  attemptedSessionPath: string,
  responseText: string,
): { nextSessionPath: string; status: 'active' | 'ended' } {
  if (responseText.startsWith('END ')) {
    return { nextSessionPath: attemptedSessionPath, status: 'ended' };
  }
  if (isInvalidMenuSelectionResponse(responseText)) {
    return { nextSessionPath: currentSessionPath, status: 'active' };
  }
  return { nextSessionPath: attemptedSessionPath, status: 'active' };
}

export function classifyResponseInputKey(key: string): 'submit' | 'end' | 'passthrough' {
  if (key === '#') return 'submit';
  if (key === 'Escape') return 'end';
  return 'passthrough';
}

export function canSubmitUssdChoice(params: {
  choice: string;
  sessionId: string | null;
  canAcceptInput: boolean;
  isSubmitting: boolean;
}): boolean {
  return Boolean(params.choice.trim() && params.sessionId && params.canAcceptInput && !params.isSubmitting);
}

export function shouldApplyUssdResponse(params: {
  activeSessionId: string | null;
  requestSessionId: string;
  activeRequestId: number;
  requestId: number;
}): boolean {
  return params.activeSessionId === params.requestSessionId && params.activeRequestId === params.requestId;
}

export function shouldClearSubmittingGuard(activeRequestId: number, requestId: number): boolean {
  return activeRequestId === requestId;
}

function getBackendBaseUrl(): string {
  const configuredUrl = process.env.NEXT_PUBLIC_API_URL;
  const fallbackUrl = process.env.NODE_ENV === 'development' ? 'http://localhost:8000' : '';
  return (configuredUrl ?? fallbackUrl).trim().replace(/\/+$/, '');
}

function createSessionId(): string {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return `web-${crypto.randomUUID()}`;
  }

  return `web-${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

async function postUssdRequest(sessionId: string, text: string): Promise<string> {
  const backendBaseUrl = getBackendBaseUrl();
  if (!backendBaseUrl) {
    throw new Error('Backend URL is not configured. Set NEXT_PUBLIC_API_URL to the FastAPI server URL.');
  }

  const controller = new AbortController();
  const timeoutId = window.setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);

  try {
    const form = new URLSearchParams({
      sessionId,
      serviceCode: SERVICE_CODE,
      phoneNumber: SIMULATOR_PHONE_NUMBER,
      text,
    });

    const response = await fetch(`${backendBaseUrl}/api/simulator/ussd`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded;charset=UTF-8',
        Accept: 'text/plain',
      },
      body: form.toString(),
      signal: controller.signal,
    });

    const responseText = (await response.text()).trim();
    if (!response.ok) {
      throw new Error(`Backend request failed (${response.status}).`);
    }
    if (!/^(CON|END)\s/.test(responseText)) {
      throw new Error('The backend returned an unexpected USSD response. Expected CON or END.');
    }

    return responseText;
  } catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError') {
      throw new Error('The backend did not respond within 15 seconds. Please try again.');
    }
    if (error instanceof TypeError) {
      throw new Error('Could not reach the backend. Check the backend URL, CORS settings and network connection.');
    }
    throw error;
  } finally {
    window.clearTimeout(timeoutId);
  }
}

export default function PhoneSimulator() {
  const [dialedNumber, setDialedNumber] = useState('');
  const [callActive, setCallActive] = useState(false);
  const [callDuration, setCallDuration] = useState(0);
  const [pwdModalOpen, setPwdModalOpen] = useState(false);
  const [highContrast, setHighContrast] = useState(false);
  const [voiceState, setVoiceState] = useState<VoicePlaybackState>({
    status: 'idle',
    source: 'none',
    promptText: '',
    errorMessage: null,
  });
  const [inputVal, setInputVal] = useState('');
  const [sessionPath, setSessionPath] = useState('');
  const [ussd, setUssd] = useState<UssdState>({ status: 'idle', screenText: '' });
  const sessionIdRef = useRef<string | null>(null);
  const pendingSessionPathRef = useRef<string | null>(null);
  const isSubmittingRef = useRef(false);
  const requestCounterRef = useRef(0);
  const voiceControllerRef = useRef<VoicePlaybackController | null>(null);
  const responseInputRef = useRef<HTMLInputElement>(null);

  const ussdVisible = ussd.status !== 'idle';
  const ussdCanAcceptInput =
    ussd.status === 'active' || (ussd.status === 'error' && pendingSessionPathRef.current !== null);

  useEffect(() => {
    if (!callActive) {
      setCallDuration(0);
      return;
    }

    const timer = window.setInterval(() => {
      setCallDuration((previous) => previous + 1);
    }, 1000);

    return () => window.clearInterval(timer);
  }, [callActive]);

  const getVoiceController = (): VoicePlaybackController => {
    if (!voiceControllerRef.current) {
      voiceControllerRef.current = createVoicePlaybackController({
        createAudio:
          typeof window !== 'undefined' && typeof Audio !== 'undefined' ? (src) => new Audio(src) : undefined,
        getSpeechSynthesis: () =>
          typeof window !== 'undefined' && 'speechSynthesis' in window ? window.speechSynthesis : null,
        createUtterance: (text) => new SpeechSynthesisUtterance(text),
        onStateChange: setVoiceState,
      });
    }
    return voiceControllerRef.current;
  };

  useEffect(() => {
    return () => {
      voiceControllerRef.current?.stop();
    };
  }, []);

  useEffect(() => {
    if (typeof document === 'undefined') return;
    if (highContrast) {
      document.documentElement.dataset.highContrast = 'true';
    } else {
      delete document.documentElement.dataset.highContrast;
    }
    return () => {
      delete document.documentElement.dataset.highContrast;
    };
  }, [highContrast]);

  const startUssdSession = async () => {
    const sessionId = createSessionId();
    const requestId = ++requestCounterRef.current;
    sessionIdRef.current = sessionId;
    pendingSessionPathRef.current = null;
    isSubmittingRef.current = false;
    voiceControllerRef.current?.stop();
    setCallActive(false);
    setSessionPath('');
    setInputVal('');
    setUssd({ status: 'connecting', screenText: 'Connecting to VoterVoice Naija...' });

    try {
      const responseText = await postUssdRequest(sessionId, '');
      if (
        !shouldApplyUssdResponse({
          activeSessionId: sessionIdRef.current,
          requestSessionId: sessionId,
          activeRequestId: requestCounterRef.current,
          requestId,
        })
      ) {
        return;
      }
      setUssd({
        status: responseText.startsWith('END ') ? 'ended' : 'active',
        screenText: responseText,
      });
      if (!responseText.startsWith('END ')) {
        window.requestAnimationFrame(() => responseInputRef.current?.focus());
      }
    } catch (error) {
      if (
        !shouldApplyUssdResponse({
          activeSessionId: sessionIdRef.current,
          requestSessionId: sessionId,
          activeRequestId: requestCounterRef.current,
          requestId,
        })
      ) {
        return;
      }
      setUssd({
        status: 'error',
        screenText: error instanceof Error ? error.message : 'The USSD request failed. Please try again.',
      });
    }
  };

  const submitUssdChoice = async () => {
    const choice = inputVal.trim();
    const sessionId = sessionIdRef.current;
    if (
      !canSubmitUssdChoice({
        choice,
        sessionId,
        canAcceptInput: ussdCanAcceptInput,
        isSubmitting: isSubmittingRef.current,
      })
    ) {
      return;
    }

    // On retry, reuse the exact unacknowledged path instead of appending the choice twice.
    // Otherwise send the cumulative path expected by the agreed USSD contract.
    const nextSessionPath = buildNextSessionPath(sessionPath, pendingSessionPathRef.current, choice);
    const requestId = ++requestCounterRef.current;
    pendingSessionPathRef.current = nextSessionPath;
    isSubmittingRef.current = true;
    setUssd((previous) => ({ ...previous, status: 'connecting', screenText: 'Sending response...' }));

    try {
      const responseText = await postUssdRequest(sessionId as string, nextSessionPath);
      if (
        !shouldApplyUssdResponse({
          activeSessionId: sessionIdRef.current,
          requestSessionId: sessionId as string,
          activeRequestId: requestCounterRef.current,
          requestId,
        })
      ) {
        return;
      }
      const result = resolveUssdSubmissionResult(sessionPath, nextSessionPath, responseText);
      setSessionPath(result.nextSessionPath);
      pendingSessionPathRef.current = null;
      setInputVal('');
      setUssd({
        status: result.status,
        screenText: responseText,
      });
      if (result.status !== 'ended') {
        window.requestAnimationFrame(() => responseInputRef.current?.focus());
      }
    } catch (error) {
      if (
        !shouldApplyUssdResponse({
          activeSessionId: sessionIdRef.current,
          requestSessionId: sessionId as string,
          activeRequestId: requestCounterRef.current,
          requestId,
        })
      ) {
        return;
      }
      setUssd({
        status: 'error',
        screenText: error instanceof Error ? error.message : 'The USSD request failed. Please try again.',
      });
    } finally {
      if (shouldClearSubmittingGuard(requestCounterRef.current, requestId)) {
        isSubmittingRef.current = false;
      }
    }
  };

  const handleKeyPress = (key: string) => {
    if (ussdCanAcceptInput) {
      if (ussd.status === 'error') {
        if (key === '#') void submitUssdChoice();
        return;
      }
      if (key === '#') {
        void submitUssdChoice();
      } else {
        setInputVal((previous) => previous + key);
      }
      return;
    }

    if (callActive) {
      getVoiceController().play(resolveVoicePrompt(key));
      return;
    }

    if (ussd.status === 'connecting' || ussd.status === 'ended') return;
    setDialedNumber((previous) => previous + key);
  };

  const handleClear = () => {
    if (ussdCanAcceptInput) {
      if (ussd.status === 'error') return;
      setInputVal((previous) => previous.slice(0, -1));
      return;
    }
    if (ussd.status === 'connecting' || ussd.status === 'ended') return;
    setDialedNumber((previous) => previous.slice(0, -1));
  };

  const handleEndCall = () => {
    requestCounterRef.current += 1;
    isSubmittingRef.current = false;
    setCallActive(false);
    setUssd({ status: 'idle', screenText: '' });
    setSessionPath('');
    setInputVal('');
    setDialedNumber('');
    sessionIdRef.current = null;
    pendingSessionPathRef.current = null;
    voiceControllerRef.current?.stop();
  };

  const handleCall = () => {
    if (ussd.status === 'active' || ussd.status === 'connecting') return;
    const trimmed = dialedNumber.trim();
    if (trimmed === SERVICE_CODE) {
      void startUssdSession();
      return;
    }

    if (trimmed === '0800' || trimmed.startsWith('0800') || trimmed === '123') {
      setCallActive(true);
      getVoiceController().play(resolveVoicePrompt('welcome'));
      return;
    }

    setDialedNumber(SERVICE_CODE);
    setUssd({ status: 'idle', screenText: '' });
  };

  const launchUssd = () => {
    setDialedNumber(SERVICE_CODE);
    void startUssdSession();
  };

  const launchVoice = () => {
    setDialedNumber('0800');
    setCallActive(true);
    getVoiceController().play(resolveVoicePrompt('welcome'));
  };

  const handleUssdFormSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    void submitUssdChoice();
  };

  const handleHardwareKeyDown = (event: KeyboardEvent<HTMLElement>) => {
    const target = event.target as HTMLElement;
    const isTextEntry = target.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(target.tagName);
    if (isTextEntry) return;

    if (/^[0-9*#]$/.test(event.key)) {
      event.preventDefault();
      handleKeyPress(event.key);
    } else if (event.key === 'Backspace') {
      event.preventDefault();
      handleClear();
    } else if (target.closest('button, a')) {
      // Let focused controls keep their native Enter/Space activation behaviour.
      return;
    } else if (event.key === 'Enter') {
      event.preventDefault();
      if (ussdCanAcceptInput) void submitUssdChoice();
      else handleCall();
    } else if (event.key === 'Escape') {
      event.preventDefault();
      handleEndCall();
    }
  };

  return (
    <section
      aria-label="VoterVoice Naija feature-phone simulator"
      tabIndex={0}
      onKeyDown={handleHardwareKeyDown}
      className="flex flex-col lg:flex-row items-center justify-center gap-8 p-4 max-w-5xl mx-auto"
    >
      <div
        className={`w-[310px] max-w-full rounded-[42px] p-4 shadow-2xl border-4 relative ${
          highContrast
            ? 'bg-[#0F172A] border-[#FAFBF9] ring-2 ring-[#0F172A]'
            : 'bg-[#1E293B] border-[#334155]'
        }`}
      >
        <div className="flex justify-center mb-3" aria-hidden="true">
          <div className={`w-12 h-1.5 rounded-full ${highContrast ? 'bg-[#FAFBF9]' : 'bg-[#475569]'}`} />
        </div>

        <div
          className={`border-4 rounded-xl p-3 min-h-[175px] max-h-[220px] overflow-y-auto font-mono shadow-inner text-xs leading-relaxed flex flex-col justify-between ${
            highContrast
              ? 'bg-[#FAFBF9] border-[#0F172A] text-[#0F172A]'
              : 'bg-[#8FA882] border-[#0F172A] text-[#0F172A]'
          }`}
          role="status"
          aria-live="polite"
          aria-atomic="true"
          aria-busy={ussd.status === 'connecting'}
        >
          {ussdVisible ? (
            <div className="flex flex-col min-h-[145px] justify-between">
              <div
                lang={detectUssdLanguage(sessionPath)}
                className="whitespace-pre-wrap break-words font-bold"
              >
                {ussd.screenText}
              </div>
              {ussdCanAcceptInput && (
                <form onSubmit={handleUssdFormSubmit} className="mt-2 flex gap-1 items-center border-t border-[#68825C] pt-2">
                  <label htmlFor="ussd-reply" className="text-[10px] font-bold">&gt;</label>
                  <input
                    ref={responseInputRef}
                    id="ussd-reply"
                    type="text"
                    inputMode="numeric"
                    autoComplete="off"
                    value={inputVal}
                    onChange={(event) => setInputVal(event.target.value)}
                    onKeyDown={(event) => {
                      const action = classifyResponseInputKey(event.key);
                      if (action === 'submit') {
                        event.preventDefault();
                        void submitUssdChoice();
                      } else if (action === 'end') {
                        event.preventDefault();
                        handleEndCall();
                      }
                    }}
                    disabled={ussd.status === 'error'}
                    placeholder="Enter choice"
                    aria-label="Enter your USSD menu choice"
                    className="bg-transparent border-none outline-none text-xs font-mono font-bold w-full min-w-0 text-[#0F172A] placeholder:text-[#1E2E1A]"
                  />
                  <button
                    type="submit"
                    disabled={!inputVal.trim() || ussd.status === 'connecting'}
                    className={`px-3 py-2 rounded text-[10px] font-bold uppercase min-h-12 min-w-12 disabled:opacity-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#0F172A] ${
                      highContrast
                        ? 'bg-[#0F172A] text-[#FAFBF9]'
                        : 'bg-[#0F172A] text-[#8FA882]'
                    }`}
                  >
                    {ussd.status === 'error' ? 'Retry' : 'Send'}
                  </button>
                </form>
              )}
              {ussd.status === 'connecting' && <p className="mt-2 font-bold">Please wait...</p>}
              {ussd.status === 'error' && (
                <p className="mt-2 font-bold">
                  {pendingSessionPathRef.current ? 'Connection failed. Press Retry or # to resend.' : 'Connection failed. Press END, then dial again.'}
                </p>
              )}
              {ussd.status === 'ended' && <p className="mt-2 font-bold">Session ended. Press END to close.</p>}
            </div>
          ) : callActive ? (
            <div className="flex flex-col justify-between min-h-[145px]">
              <div>
                <div className="flex justify-between items-center text-[10px] border-b border-[#68825C] pb-1">
                  <span className="font-bold flex items-center gap-1">
                    <Volume2 className="w-3 h-3 text-[#0F172A]" aria-hidden="true" />
                    {voiceState.status === 'loading'
                      ? 'LOADING AUDIO...'
                      : voiceState.status === 'playing'
                        ? voiceState.source === 'native-audio'
                          ? 'PLAYING NATIVE AUDIO'
                          : 'SYNTHESIZED VOICE'
                        : voiceState.status === 'error'
                          ? 'AUDIO UNAVAILABLE'
                          : 'SIMULATED 0800 AUDIO'}
                  </span>
                  <span>{Math.floor(callDuration / 60)}:{(callDuration % 60).toString().padStart(2, '0')}</span>
                </div>
                <div className="text-[11px] font-bold mt-2 text-[#0F172A] leading-tight">
                  <span className="block text-[9px] uppercase tracking-wide mb-0.5">Transcript:</span>
                  {voiceState.errorMessage ?? (voiceState.promptText || SIMULATED_CALL_LABEL)}
                </div>
              </div>
            </div>
          ) : (
            <div className="flex flex-col justify-between min-h-[145px]">
              <div className="flex justify-between text-[10px] border-b border-[#68825C] pb-1 font-bold">
                <span>MTN / GLO NG</span>
                <span>2G ●●●</span>
              </div>
              <div className="my-auto text-center py-4">
                {dialedNumber ? (
                  <div className="text-sm font-bold tracking-wider break-all">{dialedNumber}</div>
                ) : (
                  <div>
                    <div className="font-extrabold text-sm tracking-wide text-[#0A3D18]">VOTERVOICE NAIJA</div>
                    <div className="text-[10px] text-[#0F172A] mt-1">Dial {SERVICE_CODE} to start USSD</div>
                  </div>
                )}
              </div>
              <div className="flex justify-between text-[9px] font-bold border-t border-[#68825C] pt-1">
                <span>Menu</span>
                <span>Names</span>
              </div>
            </div>
          )}
        </div>

        <div className="grid grid-cols-3 gap-2 my-3">
          <button
            type="button"
            onClick={handleCall}
            aria-label="Call or start the dialled service"
            title="Call / Start service"
            className={`p-2.5 rounded-lg flex items-center justify-center font-bold text-xs shadow min-h-12 min-w-12 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white ${
              highContrast
                ? 'bg-[#FAFBF9] text-[#0F172A] border-2 border-[#FAFBF9]'
                : 'bg-[#008751] hover:bg-[#0A5A38] text-white'
            }`}
          >
            <Phone className="w-5 h-5" aria-hidden="true" />
          </button>
          <button
            type="button"
            onClick={handleClear}
            aria-label="Clear the last entered digit"
            className={`p-2.5 rounded-lg font-bold text-xs shadow flex items-center justify-center min-h-12 min-w-12 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white ${
              highContrast
                ? 'bg-[#0F172A] text-[#FAFBF9] border-2 border-[#FAFBF9]'
                : 'bg-[#334155] hover:bg-[#475569] text-white'
            }`}
          >
            CLEAR
          </button>
          <button
            type="button"
            onClick={handleEndCall}
            aria-label="End call or close USSD session"
            title="End Call / Close Session"
            className={`p-2.5 rounded-lg flex items-center justify-center font-bold text-xs shadow min-h-12 min-w-12 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white ${
              highContrast
                ? 'bg-[#FAFBF9] text-[#0F172A] border-2 border-[#FAFBF9]'
                : 'bg-[#DC2626] hover:bg-[#B91C1C] text-white'
            }`}
          >
            <PhoneOff className="w-5 h-5" aria-hidden="true" />
          </button>
        </div>

        <div className="grid grid-cols-3 gap-2">
          {[
            { key: '1', sub: '.,' }, { key: '2', sub: 'ABC' }, { key: '3', sub: 'DEF' },
            { key: '4', sub: 'GHI' }, { key: '5', sub: 'JKL' }, { key: '6', sub: 'MNO' },
            { key: '7', sub: 'PQRS' }, { key: '8', sub: 'TUV' }, { key: '9', sub: 'WXYZ' },
            { key: '*', sub: 'USSD', label: 'Star key (USSD)' },
            { key: '0', sub: '+', label: 'Key 0' },
            { key: '#', sub: 'SEND', label: 'Hash key (Send)' },
          ].map(({ key, sub, label }) => (
            <button
              type="button"
              key={key}
              onClick={() => handleKeyPress(key)}
              aria-label={label ?? `Key ${key}`}
              className={`py-2 px-1 rounded-lg text-center shadow transition-colors motion-reduce:transition-none min-h-12 min-w-12 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white ${
                highContrast
                  ? 'bg-[#0F172A] text-[#FAFBF9] border-2 border-[#FAFBF9] hover:bg-[#FAFBF9] hover:text-[#0F172A]'
                  : 'bg-[#334155] hover:bg-[#475569] active:bg-[#64748B] text-white'
              }`}
            >
              <span className="block font-bold text-sm leading-none">{key}</span>
              <span className={`block text-[8px] tracking-tighter mt-1 ${highContrast ? 'text-current' : 'text-gray-300'}`}>{sub}</span>
            </button>
          ))}
        </div>
      </div>

      <div
        className={`flex-1 max-w-md p-6 rounded-2xl border-2 shadow-sm transition-colors motion-reduce:transition-none ${
          highContrast
            ? 'bg-[#FAFBF9] text-[#0F172A] border-[#0F172A]'
            : 'bg-white text-[#0F172A] border-gray-200'
        }`}
      >
        <div className="flex items-center justify-between gap-2 mb-3 flex-wrap">
          <div className="flex items-center gap-2 flex-wrap">
            <span
              className={`font-bold text-xs px-2.5 py-1 rounded-full uppercase tracking-wider ${
                highContrast
                  ? 'bg-[#0F172A] text-[#FAFBF9]'
                  : 'bg-[#DCFCE7] text-[#0A5A38]'
              }`}
            >
              Backend-connected USSD
            </span>
            <span
              className={`font-bold text-xs px-2.5 py-1 rounded-full ${
                highContrast
                  ? 'border-2 border-[#0F172A] text-[#0F172A]'
                  : 'bg-[#FEF3C7] text-[#92400E]'
              }`}
            >
              Live API response
            </span>
          </div>

          <button
            type="button"
            onClick={() => setHighContrast((previous) => !previous)}
            {...getHighContrastToggleAttributes(highContrast)}
            className={`min-h-12 min-w-12 px-3 rounded-xl border-2 text-xs font-extrabold inline-flex items-center gap-1.5 transition-colors motion-reduce:transition-none focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#0F172A] ${
              highContrast
                ? 'bg-[#0F172A] text-[#FAFBF9] border-[#0F172A]'
                : 'bg-[#FAFBF9] text-[#0F172A] border-[#0F172A] hover:bg-gray-100'
            }`}
          >
            <Contrast className="w-4 h-4" aria-hidden="true" />
            {highContrast ? 'High Contrast: ON' : 'High Contrast'}
          </button>
        </div>

        <span className="sr-only" role="status" aria-live="polite">
          {highContrast ? 'High-contrast mode enabled' : 'Standard theme active'}
        </span>

        <h3 className="text-xl font-extrabold mb-2">Test the Feature-Phone Experience</h3>
        <p className={`text-xs mb-4 leading-relaxed ${highContrast ? 'text-[#0F172A]' : 'text-[#475569]'}`}>
          The USSD menus are supplied by the VoterVoice backend. Enter a menu choice on the keypad and send it to continue the session.
        </p>

        <div className="space-y-2 mb-4">
          <button
            type="button"
            onClick={launchUssd}
            className={`w-full text-left p-3 rounded-xl border-2 flex items-center justify-between gap-3 transition-colors motion-reduce:transition-none min-h-14 min-w-12 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#0F172A] ${
              highContrast
                ? 'bg-[#FAFBF9] text-[#0F172A] border-[#0F172A] hover:bg-[#0F172A] hover:text-[#FAFBF9]'
                : 'bg-[#F1F5F9] hover:bg-[#E2E8F0] border-gray-200 text-[#0F172A]'
            }`}
          >
            <span>
              <span className="block text-xs font-bold">Dial {SERVICE_CODE}</span>
              <span className={`block text-[11px] ${highContrast ? 'text-current' : 'text-[#475569]'}`}>Start a real backend USSD session</span>
            </span>
            <span className={`text-xs font-bold whitespace-nowrap ${highContrast ? 'text-current' : 'text-[#0A5A38]'}`}>Launch →</span>
          </button>

          <button
            type="button"
            onClick={launchVoice}
            aria-label={SIMULATED_CALL_LABEL}
            className={`w-full text-left p-3 rounded-xl border-2 flex items-center justify-between gap-3 transition-colors motion-reduce:transition-none min-h-14 min-w-12 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#0F172A] ${
              highContrast
                ? 'bg-[#FAFBF9] text-[#0F172A] border-[#0F172A] hover:bg-[#0F172A] hover:text-[#FAFBF9]'
                : 'bg-[#F0FDF4] hover:bg-[#DCFCE7] border-[#86EFAC] text-[#0A5A38]'
            }`}
          >
            <span>
              <span className="block text-xs font-bold">{SIMULATED_CALL_LABEL}</span>
              <span className={`block text-[11px] ${highContrast ? 'text-current' : 'text-[#0A5A38]'}`}>Plays /audio/ prompts with synthesized voice fallback</span>
            </span>
            <span className={`text-xs font-bold whitespace-nowrap ${highContrast ? 'text-current' : 'text-[#0A5A38]'}`}>Demo →</span>
          </button>

          <button
            type="button"
            onClick={() => setPwdModalOpen(true)}
            aria-label="Open visual voting guidance modal"
            className={`w-full text-left p-3 rounded-xl border-2 flex items-center justify-between gap-3 transition-colors motion-reduce:transition-none min-h-14 min-w-12 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#0F172A] ${
              highContrast
                ? 'bg-[#0F172A] text-[#FAFBF9] border-[#0F172A]'
                : 'bg-[#EFF6FF] hover:bg-[#DBEAFE] border-[#93C5FD] text-[#0F172A]'
            }`}
          >
            <span className="flex items-center gap-2.5">
              <Eye className={`w-4 h-4 shrink-0 ${highContrast ? 'text-[#FAFBF9]' : 'text-[#0369A1]'}`} aria-hidden="true" />
              <span>
                <span className="block text-xs font-bold">Open Visual Voting Guide</span>
                <span className={`block text-[11px] ${highContrast ? 'text-[#FAFBF9]' : 'text-[#334155]'}`}>5-step visual guide for Deaf &amp; PWD voters</span>
              </span>
            </span>
            <span className={`text-xs font-bold whitespace-nowrap ${highContrast ? 'text-[#FAFBF9]' : 'text-[#0369A1]'}`}>Open →</span>
          </button>
        </div>

        <div
          className={`border-2 rounded-xl p-3 text-xs space-y-1.5 ${
            highContrast
              ? 'bg-[#FAFBF9] border-[#0F172A] text-[#0F172A]'
              : 'bg-[#FAFBF9] border-gray-200 text-[#334155]'
          }`}
        >
          <div className="font-bold text-[#0F172A] flex items-center gap-1.5">
            <ShieldCheck className={`w-4 h-4 ${highContrast ? 'text-[#0F172A]' : 'text-[#008751]'}`} aria-hidden="true" />
            Simulator controls
          </div>
          <p>Use the on-screen buttons or your keyboard. Press Enter or # to send a menu choice, Backspace to clear, and Escape to end the session.</p>
          <p className={`text-[11px] ${highContrast ? 'text-[#0F172A]' : 'text-[#475569]'}`}>The browser sends a synthetic phone number for this demo, not a real caller number.</p>
        </div>
      </div>

      <EC30PWDGuidanceModal
        isOpen={pwdModalOpen}
        onClose={() => setPwdModalOpen(false)}
        highContrast={highContrast}
      />
    </section>
  );
}
