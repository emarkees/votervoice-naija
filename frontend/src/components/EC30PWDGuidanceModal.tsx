'use client';

import { useEffect, useRef, useState } from 'react';
import { X, ChevronLeft, ChevronRight, Eye, ShieldCheck, ExternalLink } from 'lucide-react';

export interface EC30PWDStep {
  id: 'accreditation' | 'thumbprinting' | 'secrecy' | 'folding' | 'casting';
  stepNumber: number;
  title: string;
  summary: string;
  visualCaption: string;
  keyPoints: string[];
}

export const EC30PWD_SOURCES = [
  {
    label: 'INEC Voter Education and Guidelines',
    url: 'https://www.inecnigeria.org/voters/education',
  },
  {
    label: 'INEC Inclusion of Persons with Disabilities (EC30 PWD)',
    url: 'https://wp1.inecnigeria.org/inec-and-the-inclusion-of-women-in-the-electoral-process-compliance-with-the-discrimination-against-persons-with-disabilities/',
  },
] as const;

export const EC30PWD_DISCLAIMER =
  'Simplified educational visual guide based on published INEC voter-education material, not the official physical EC30 PWD poster.';

export const EC30PWD_PWD_CONTEXT =
  'The EC30 PWD written-instruction poster is an assistive resource for hearing-impaired voters. Appropriate assistive materials are provided for voters with disabilities.';

export const EC30PWD_GUIDANCE_STEPS: EC30PWDStep[] = [
  {
    id: 'accreditation',
    stepNumber: 1,
    title: 'Accreditation',
    summary:
      'Present your physical Permanent Voter Card (PVC) at your registered polling unit for BVAS biometric accreditation.',
    visualCaption: 'Present Physical PVC → BVAS Fingerprint (or Facial Recognition)',
    keyPoints: [
      'Present your physical PVC at your registered polling unit.',
      'BVAS biometric accreditation uses fingerprints; facial recognition is used if fingerprint capture fails.',
      'Appropriate assistive materials are provided for voters with disabilities.',
    ],
  },
  {
    id: 'thumbprinting',
    stepNumber: 2,
    title: 'Thumbprinting',
    summary:
      'Thumbprint cleanly inside the box corresponding to your chosen party symbol.',
    visualCaption: 'Thumbprint Cleanly Inside One Chosen Party Box',
    keyPoints: [
      'Place your inked thumbprint squarely inside the box for your chosen party symbol.',
      'Avoid smudging or marking across adjacent party boxes.',
    ],
  },
  {
    id: 'secrecy',
    stepNumber: 3,
    title: 'Secrecy',
    summary:
      'Mark your ballot inside the voting cubicle, privately, without showing your marked ballot to anyone.',
    visualCaption: 'Mark Ballot Privately Inside the Voting Cubicle',
    keyPoints: [
      'Mark your ballot inside the voting cubicle, privately.',
      'Keep your vote confidential before folding and casting.',
    ],
  },
  {
    id: 'folding',
    stepNumber: 4,
    title: 'Folding',
    summary:
      'Fold the marked ballot vertically inward so wet ink stays inside and your choice remains secret.',
    visualCaption: 'Fold Ballot Vertically Inward',
    keyPoints: [
      'Fold the ballot vertically inward (length-wise).',
      'Inward vertical folding helps prevent ink from transferring onto another party box.',
    ],
  },
  {
    id: 'casting',
    stepNumber: 5,
    title: 'Casting',
    summary:
      'Walk to the designated ballot box and deposit your folded ballot inside.',
    visualCaption: 'Deposit Folded Ballot into the Designated Ballot Box',
    keyPoints: [
      'Deposit your folded ballot in the designated ballot box.',
      'Hearing-impaired voters can refer to the EC30 PWD written-instruction poster at the polling unit.',
    ],
  },
];

export function getNextStepIndex(currentIndex: number, totalSteps: number): number {
  return Math.min(Math.max(0, totalSteps - 1), currentIndex + 1);
}

export function getPreviousStepIndex(currentIndex: number): number {
  return Math.max(0, currentIndex - 1);
}

export function classifyModalKeyDown(
  key: string,
  currentIndex: number,
  totalSteps: number,
  isTabFocused = true,
): { action: 'close' | 'prev' | 'next' | 'first' | 'last' | 'none'; nextIndex: number } {
  if (key === 'Escape') {
    return { action: 'close', nextIndex: currentIndex };
  }
  if (!isTabFocused || totalSteps <= 0) {
    return { action: 'none', nextIndex: currentIndex };
  }
  if (key === 'ArrowRight') {
    return { action: 'next', nextIndex: (currentIndex + 1) % totalSteps };
  }
  if (key === 'ArrowLeft') {
    return { action: 'prev', nextIndex: (currentIndex - 1 + totalSteps) % totalSteps };
  }
  if (key === 'Home') {
    return { action: 'first', nextIndex: 0 };
  }
  if (key === 'End') {
    return { action: 'last', nextIndex: totalSteps - 1 };
  }
  return { action: 'none', nextIndex: currentIndex };
}

export function filterVisibleFocusableElements<
  T extends { hasAttribute: (name: string) => boolean; closest: (selector: string) => unknown },
>(elements: T[]): T[] {
  return elements.filter((element) => !element.hasAttribute('hidden') && !element.closest('[hidden]'));
}

export function resolveFocusTrapIndex(
  focusableCount: number,
  currentIndex: number,
  shiftKey: boolean,
): number | null {
  if (focusableCount <= 0) return null;
  if (currentIndex < 0) {
    return shiftKey ? focusableCount - 1 : 0;
  }
  if (shiftKey && currentIndex === 0) {
    return focusableCount - 1;
  }
  if (!shiftKey && currentIndex >= focusableCount - 1) {
    return 0;
  }
  return null;
}

export function getStepTabIndex(isSelected: boolean): 0 | -1 {
  return isSelected ? 0 : -1;
}

function StepIllustration({ stepId, highContrast }: { stepId: EC30PWDStep['id']; highContrast: boolean }) {
  const stroke = highContrast ? '#FAFBF9' : '#0F172A';
  const accent = highContrast ? '#FAFBF9' : '#008751';
  const cardBg = highContrast ? '#0F172A' : '#FFFFFF';
  const subtleBg = highContrast ? '#1E293B' : '#E8F5E9';

  if (stepId === 'accreditation') {
    return (
      <svg viewBox="0 0 280 110" className="w-full h-28" role="img" aria-label="Illustration of a PVC card followed by a BVAS biometric verification device">
        <rect x="16" y="16" width="84" height="78" rx="8" fill={cardBg} stroke={stroke} strokeWidth="2.5" />
        <rect x="28" y="28" width="24" height="24" rx="4" fill={subtleBg} stroke={accent} strokeWidth="2" />
        <line x1="28" y1="64" x2="84" y2="64" stroke={stroke} strokeWidth="2.5" strokeLinecap="round" />
        <line x1="28" y1="76" x2="72" y2="76" stroke={stroke} strokeWidth="2.5" strokeLinecap="round" />
        <path d="M112 55 H142" stroke={accent} strokeWidth="3.5" strokeLinecap="round" />
        <path d="M134 47 L144 55 L134 63" fill="none" stroke={accent} strokeWidth="3.5" strokeLinecap="round" />
        <rect x="156" y="14" width="108" height="82" rx="10" fill={cardBg} stroke={stroke} strokeWidth="2.5" />
        <rect x="170" y="24" width="80" height="42" rx="6" fill={subtleBg} stroke={accent} strokeWidth="2" />
        <circle cx="210" cy="45" r="11" fill="none" stroke={accent} strokeWidth="2.5" />
        <path d="M204 45 L209 50 L218 40" fill="none" stroke={accent} strokeWidth="2.5" strokeLinecap="round" />
        <text x="210" y="84" textAnchor="middle" fontSize="10" fontWeight="bold" fill={stroke}>
          PVC + BVAS
        </text>
      </svg>
    );
  }

  if (stepId === 'thumbprinting') {
    return (
      <svg viewBox="0 0 280 110" className="w-full h-28" role="img" aria-label="Illustration of a ballot paper with a thumbprint placed cleanly inside one party box">
        <rect x="64" y="12" width="152" height="86" rx="8" fill={cardBg} stroke={stroke} strokeWidth="2.5" />
        <rect x="78" y="24" width="124" height="26" rx="4" fill={subtleBg} stroke={accent} strokeWidth="2" />
        <rect x="86" y="30" width="16" height="14" rx="2" fill="none" stroke={stroke} strokeWidth="1.5" />
        <circle cx="180" cy="37" r="8" fill={accent} />
        <rect x="78" y="58" width="124" height="26" rx="4" fill="none" stroke={stroke} strokeWidth="2" />
        <rect x="86" y="64" width="16" height="14" rx="2" fill="none" stroke={stroke} strokeWidth="1.5" />
      </svg>
    );
  }

  if (stepId === 'secrecy') {
    return (
      <svg viewBox="0 0 280 110" className="w-full h-28" role="img" aria-label="Illustration of a private voting cubicle">
        <path d="M74 96 V20 H206 V96" fill={subtleBg} stroke={stroke} strokeWidth="3" strokeLinejoin="round" />
        <rect x="108" y="38" width="64" height="44" rx="6" fill={cardBg} stroke={accent} strokeWidth="2.5" />
        <text x="140" y="64" textAnchor="middle" fontSize="10" fontWeight="bold" fill={stroke}>
          CUBICLE
        </text>
      </svg>
    );
  }

  if (stepId === 'folding') {
    return (
      <svg viewBox="0 0 280 110" className="w-full h-28" role="img" aria-label="Illustration of a ballot paper being folded vertically inward">
        <rect x="40" y="14" width="84" height="82" rx="6" fill={cardBg} stroke={stroke} strokeWidth="2.5" />
        <line x1="82" y1="14" x2="82" y2="96" stroke={accent} strokeWidth="2" strokeDasharray="4 3" />
        <path d="M138 55 H168" stroke={accent} strokeWidth="3.5" strokeLinecap="round" />
        <path d="M160 47 L170 55 L160 63" fill="none" stroke={accent} strokeWidth="3.5" strokeLinecap="round" />
        <rect x="184" y="14" width="42" height="82" rx="6" fill={subtleBg} stroke={stroke} strokeWidth="2.5" />
        <path d="M226 42 C214 42, 206 49, 198 56" fill="none" stroke={accent} strokeWidth="2.5" strokeLinecap="round" />
      </svg>
    );
  }

  return (
    <svg viewBox="0 0 280 110" className="w-full h-28" role="img" aria-label="Illustration of a folded ballot paper being dropped into a ballot box">
      <rect x="92" y="40" width="96" height="58" rx="8" fill={cardBg} stroke={stroke} strokeWidth="2.5" />
      <rect x="114" y="46" width="52" height="7" rx="3" fill={accent} />
      <rect x="128" y="12" width="24" height="32" rx="4" fill={subtleBg} stroke={stroke} strokeWidth="2" />
      <path d="M140 56 V70" stroke={accent} strokeWidth="2.5" strokeLinecap="round" />
      <path d="M133 64 L140 71 L147 64" fill="none" stroke={accent} strokeWidth="2.5" strokeLinecap="round" />
      <text x="140" y="88" textAnchor="middle" fontSize="10" fontWeight="bold" fill={stroke}>
        BALLOT BOX
      </text>
    </svg>
  );
}

export interface EC30PWDGuidanceModalProps {
  isOpen: boolean;
  onClose: () => void;
  highContrast?: boolean;
}

export default function EC30PWDGuidanceModal({
  isOpen,
  onClose,
  highContrast = false,
}: EC30PWDGuidanceModalProps) {
  const [stepIndex, setStepIndex] = useState(0);
  const dialogRef = useRef<HTMLDivElement>(null);
  const closeButtonRef = useRef<HTMLButtonElement>(null);
  const previousFocusRef = useRef<HTMLElement | null>(null);
  const tabRefs = useRef<Array<HTMLButtonElement | null>>([]);
  const onCloseRef = useRef(onClose);
  onCloseRef.current = onClose;

  useEffect(() => {
    if (!isOpen) return;
    previousFocusRef.current = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    closeButtonRef.current?.focus();

    return () => {
      previousFocusRef.current?.focus();
    };
  }, [isOpen]);

  useEffect(() => {
    if (!isOpen) return;

    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Tab' && dialogRef.current) {
        const focusable = filterVisibleFocusableElements(
          Array.from(
            dialogRef.current.querySelectorAll<HTMLElement>(
              'button:not([disabled]), a[href], [tabindex]:not([tabindex="-1"])',
            ),
          ),
        );
        const currentIndex = document.activeElement instanceof HTMLElement
          ? focusable.indexOf(document.activeElement)
          : -1;
        const nextFocusIndex = resolveFocusTrapIndex(focusable.length, currentIndex, event.shiftKey);
        if (nextFocusIndex !== null) {
          event.preventDefault();
          focusable[nextFocusIndex]?.focus();
          return;
        }
      }

      const isTabFocused =
        document.activeElement instanceof HTMLElement &&
        tabRefs.current.includes(document.activeElement as HTMLButtonElement);
      const result = classifyModalKeyDown(
        event.key,
        stepIndex,
        EC30PWD_GUIDANCE_STEPS.length,
        isTabFocused,
      );
      if (result.action === 'close') {
        event.preventDefault();
        onCloseRef.current();
      } else if (
        result.action === 'next' ||
        result.action === 'prev' ||
        result.action === 'first' ||
        result.action === 'last'
      ) {
        event.preventDefault();
        setStepIndex(result.nextIndex);
        tabRefs.current[result.nextIndex]?.focus();
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isOpen, stepIndex]);

  if (!isOpen) return null;

  const currentStep = EC30PWD_GUIDANCE_STEPS[stepIndex];
  const totalSteps = EC30PWD_GUIDANCE_STEPS.length;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4"
      role="presentation"
      onClick={onClose}
    >
      <div
        ref={dialogRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby="ec30pwd-guidance-title"
        aria-describedby="ec30pwd-guidance-disclaimer"
        onClick={(event) => event.stopPropagation()}
        className={`w-full max-w-xl rounded-2xl border-2 p-5 sm:p-6 shadow-2xl max-h-[90vh] overflow-y-auto ${
          highContrast
            ? 'bg-[#0F172A] text-[#FAFBF9] border-[#FAFBF9]'
            : 'bg-[#FAFBF9] text-[#0F172A] border-[#0F172A]'
        }`}
      >
        <div className="flex items-start justify-between gap-3 border-b pb-4 border-current/20">
          <div>
            <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider">
              <Eye className="w-4 h-4" aria-hidden="true" />
              <span>Voter Education Visual Guide (Inspired by EC30 PWD)</span>
            </div>
            <h2 id="ec30pwd-guidance-title" className="text-lg sm:text-xl font-extrabold mt-1">
              Step {currentStep.stepNumber} of {totalSteps}: {currentStep.title}
            </h2>
          </div>

          <button
            ref={closeButtonRef}
            type="button"
            onClick={onClose}
            aria-label="Close EC30PWD visual guidance modal"
            className={`min-h-12 min-w-12 rounded-xl border-2 flex items-center justify-center font-bold transition-colors motion-reduce:transition-none focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 ${
              highContrast
                ? 'border-[#FAFBF9] bg-[#0F172A] text-[#FAFBF9] hover:bg-[#1E293B] focus-visible:outline-[#FAFBF9]'
                : 'border-[#0F172A] bg-white text-[#0F172A] hover:bg-gray-100 focus-visible:outline-[#0F172A]'
            }`}
          >
            <X className="w-5 h-5" aria-hidden="true" />
          </button>
        </div>

        <p
          id="ec30pwd-guidance-disclaimer"
          className={`mt-3 text-xs font-semibold rounded-lg border px-3 py-2 ${
            highContrast
              ? 'border-[#FAFBF9] bg-[#1E293B] text-[#FAFBF9]'
              : 'border-amber-300 bg-amber-50 text-[#0F172A]'
          }`}
        >
          {EC30PWD_DISCLAIMER}
        </p>

        {/* 5-Step Tabs */}
        <div className="grid grid-cols-2 sm:grid-cols-5 gap-2 my-4" role="tablist" aria-label="Five voting steps">
          {EC30PWD_GUIDANCE_STEPS.map((step, index) => {
            const selected = index === stepIndex;
            return (
              <button
                key={step.id}
                ref={(el) => {
                  tabRefs.current[index] = el;
                }}
                type="button"
                role="tab"
                tabIndex={getStepTabIndex(selected)}
                id={`ec30pwd-tab-${step.id}`}
                aria-controls={`ec30pwd-panel-${step.id}`}
                aria-selected={selected}
                aria-label={`Step ${step.stepNumber}: ${step.title}`}
                onClick={() => setStepIndex(index)}
                className={`min-h-12 min-w-12 rounded-xl border-2 px-2 py-2 text-xs font-extrabold transition-colors motion-reduce:transition-none focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 ${
                  selected
                    ? highContrast
                      ? 'bg-[#FAFBF9] text-[#0F172A] border-[#FAFBF9] focus-visible:outline-[#FAFBF9]'
                      : 'bg-[#0A5A38] text-white border-[#0A5A38] focus-visible:outline-[#0F172A]'
                    : highContrast
                      ? 'bg-[#0F172A] text-[#FAFBF9] border-[#FAFBF9]/60 hover:border-[#FAFBF9] focus-visible:outline-[#FAFBF9]'
                      : 'bg-white text-[#0F172A] border-gray-300 hover:border-[#0F172A] focus-visible:outline-[#0F172A]'
                }`}
              >
                {step.stepNumber}. {step.title.slice(0, 5)}
              </button>
            );
          })}
        </div>

        {/* Visual Illustration & Instructions (all 5 tabpanels rendered for aria-controls) */}
        {EC30PWD_GUIDANCE_STEPS.map((step, index) => {
          const isSelected = index === stepIndex;
          return (
            <div
              key={step.id}
              role="tabpanel"
              tabIndex={0}
              id={`ec30pwd-panel-${step.id}`}
              aria-labelledby={`ec30pwd-tab-${step.id}`}
              hidden={!isSelected}
              className="focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2"
            >
              <div
                className={`rounded-xl border-2 p-4 mb-4 ${
                  highContrast ? 'bg-[#0F172A] border-[#FAFBF9]' : 'bg-white border-gray-300'
                }`}
              >
                <StepIllustration stepId={step.id} highContrast={highContrast} />
                <p className="text-center text-xs font-bold mt-2">{step.visualCaption}</p>
              </div>

              {/* Step Instructions */}
              <div className="space-y-3">
                <p className="text-sm font-semibold leading-relaxed">{step.summary}</p>
                <ul className="space-y-1.5 text-xs sm:text-sm list-disc pl-5">
                  {step.keyPoints.map((point) => (
                    <li key={point}>{point}</li>
                  ))}
                </ul>
                <div className="text-xs rounded-xl border border-current/25 p-3 flex items-start gap-2">
                  <ShieldCheck className="w-4 h-4 shrink-0 mt-0.5" aria-hidden="true" />
                  <span>{EC30PWD_PWD_CONTEXT}</span>
                </div>
              </div>
            </div>
          );
        })}

        {/* Source References */}
        <div className="mt-4 pt-3 border-t border-current/20 text-xs space-y-1">
          <div className="font-bold uppercase tracking-wide text-[11px]">Verified INEC Sources</div>
          <ul className="space-y-1">
            {EC30PWD_SOURCES.map((source) => (
              <li key={source.url}>
                <a
                  href={source.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="min-h-12 min-w-12 py-2 inline-flex items-center gap-1.5 underline font-medium focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2"
                >
                  <span>{source.label}</span>
                  <ExternalLink className="w-3 h-3" aria-hidden="true" />
                </a>
              </li>
            ))}
          </ul>
        </div>

        {/* Previous / Next Controls */}
        <div className="flex items-center justify-between gap-3 mt-5 pt-4 border-t border-current/20">
          <button
            type="button"
            onClick={() => setStepIndex((prev) => getPreviousStepIndex(prev))}
            disabled={stepIndex === 0}
            aria-label="Previous step"
            className={`min-h-12 min-w-12 px-4 rounded-xl border-2 font-bold text-xs sm:text-sm inline-flex items-center gap-1.5 disabled:opacity-40 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 ${
              highContrast
                ? 'border-[#FAFBF9] bg-[#0F172A] text-[#FAFBF9] focus-visible:outline-[#FAFBF9]'
                : 'border-[#0F172A] bg-white text-[#0F172A] focus-visible:outline-[#0F172A]'
            }`}
          >
            <ChevronLeft className="w-4 h-4" aria-hidden="true" />
            Previous
          </button>

          {stepIndex < totalSteps - 1 ? (
            <button
              type="button"
              onClick={() => setStepIndex((prev) => getNextStepIndex(prev, totalSteps))}
              aria-label="Next step"
              className={`min-h-12 min-w-12 px-5 rounded-xl border-2 font-bold text-xs sm:text-sm inline-flex items-center gap-1.5 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 ${
                highContrast
                  ? 'border-[#FAFBF9] bg-[#FAFBF9] text-[#0F172A] focus-visible:outline-[#FAFBF9]'
                  : 'border-[#008751] bg-[#008751] text-white focus-visible:outline-[#0F172A]'
              }`}
            >
              Next
              <ChevronRight className="w-4 h-4" aria-hidden="true" />
            </button>
          ) : (
            <button
              type="button"
              onClick={onClose}
              aria-label="Finish visual guide"
              className={`min-h-12 min-w-12 px-5 rounded-xl border-2 font-bold text-xs sm:text-sm focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 ${
                highContrast
                  ? 'border-[#FAFBF9] bg-[#FAFBF9] text-[#0F172A] focus-visible:outline-[#FAFBF9]'
                  : 'border-[#008751] bg-[#008751] text-white focus-visible:outline-[#0F172A]'
              }`}
            >
              Done
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
