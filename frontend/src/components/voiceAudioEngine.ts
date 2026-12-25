export type VoicePlaybackStatus = 'idle' | 'loading' | 'playing' | 'ended' | 'error';
export type VoicePlaybackSource = 'none' | 'native-audio' | 'speech-synthesis';

export interface VoiceAudioPrompt {
  id: string;
  /**
   * Relative public path under `frontend/public/audio/`, e.g. `/audio/<approved-file>.mp3`.
   * Remains `null` until Richard's 10 approved Hausa/Pidgin MP3 recordings (15-20s each)
   * are delivered into `frontend/public/audio/`.
   */
  audioPath: string | null;
  promptText: string;
  assetStatus: 'pending-asset' | 'ready';
  language?: 'en' | 'pcm' | 'ha';
}

export interface VoicePlaybackState {
  status: VoicePlaybackStatus;
  source: VoicePlaybackSource;
  promptText: string;
  errorMessage: string | null;
}

/**
 * Single manifest for simulated 0800 audio prompts (demo only, not a live toll-free number).
 * Expected asset format: MP3 clips in `frontend/public/audio/{intent_id}_{lang}.mp3`.
 * No filenames are fabricated prior to asset delivery.
 */
export const VOICE_AUDIO_MANIFEST: Record<'welcome', VoiceAudioPrompt> = {
  welcome: {
    id: 'welcome',
    audioPath: null,
    promptText: 'Welcome to VoterVoice Naija. Simulated 0800 audio demo (not a live number).',
    assetStatus: 'pending-asset',
    language: 'en',
  },
};

export function resolveIntentAudioPath(intentId: string, lang: 'en' | 'pcm' | 'ha'): string {
  return `/audio/${intentId}_${lang}.mp3`;
}

export function resolveVoicePrompt(key: string): VoiceAudioPrompt {
  if (key === 'welcome') {
    return VOICE_AUDIO_MANIFEST.welcome;
  }

  return {
    id: `dtmf-${key}`,
    audioPath: null,
    promptText: `Key ${key} received. Approved voice prompts will be connected once the audio files are supplied.`,
    assetStatus: 'pending-asset',
  };
}

export interface AudioLike {
  play: () => Promise<void> | void;
  pause: () => void;
  currentTime: number;
  onplay: ((...args: never[]) => unknown) | null;
  onended: ((...args: never[]) => unknown) | null;
  onerror: ((...args: never[]) => unknown) | null;
}

export interface SpeechUtteranceLike {
  text: string;
  rate: number;
  pitch: number;
  onstart: ((...args: never[]) => unknown) | null;
  onend: ((...args: never[]) => unknown) | null;
  onerror: ((...args: never[]) => unknown) | null;
}

export interface SpeechSynthesisLike<TUtterance extends SpeechUtteranceLike = SpeechUtteranceLike> {
  cancel: () => void;
  speak: (utterance: TUtterance) => void;
}

export interface VoicePlaybackControllerDeps<TUtterance extends SpeechUtteranceLike = SpeechUtteranceLike> {
  createAudio?: (src: string) => AudioLike;
  getSpeechSynthesis?: () => SpeechSynthesisLike<TUtterance> | null;
  createUtterance?: (text: string) => TUtterance;
  onStateChange: (state: VoicePlaybackState) => void;
}

export interface VoicePlaybackController {
  play: (prompt: VoiceAudioPrompt) => void;
  stop: () => void;
  getGeneration: () => number;
}

const INITIAL_VOICE_STATE: VoicePlaybackState = {
  status: 'idle',
  source: 'none',
  promptText: '',
  errorMessage: null,
};

export function createVoicePlaybackController<
  TUtterance extends SpeechUtteranceLike = SpeechUtteranceLike,
>(deps: VoicePlaybackControllerDeps<TUtterance>): VoicePlaybackController {
  let generation = 0;
  let activeAudio: AudioLike | null = null;

  const stopActiveMedia = () => {
    if (activeAudio) {
      activeAudio.onplay = null;
      activeAudio.onended = null;
      activeAudio.onerror = null;
      activeAudio.pause();
      activeAudio.currentTime = 0;
      activeAudio = null;
    }

    const synth = deps.getSpeechSynthesis?.() ?? null;
    synth?.cancel();
  };

  const speakFallback = (prompt: VoiceAudioPrompt, callGeneration: number) => {
    if (callGeneration !== generation) return;

    // Never speak Pidgin or Hausa text with a non-matching browser voice; show transcript instead.
    if (prompt.language === 'pcm' || prompt.language === 'ha') {
      deps.onStateChange({
        status: 'ended',
        source: 'none',
        promptText: prompt.promptText,
        errorMessage: null,
      });
      return;
    }

    const synth = deps.getSpeechSynthesis?.() ?? null;
    if (!synth || !deps.createUtterance) {
      deps.onStateChange({
        status: 'error',
        source: 'none',
        promptText: prompt.promptText,
        errorMessage: 'Speech playback is not available in this browser.',
      });
      return;
    }

    synth.cancel();
    const utterance = deps.createUtterance(prompt.promptText);
    utterance.rate = 0.95;
    utterance.pitch = 1;

    utterance.onstart = () => {
      if (callGeneration !== generation) return;
      deps.onStateChange({
        status: 'playing',
        source: 'speech-synthesis',
        promptText: prompt.promptText,
        errorMessage: null,
      });
    };

    utterance.onend = () => {
      if (callGeneration !== generation) return;
      deps.onStateChange({
        status: 'ended',
        source: 'speech-synthesis',
        promptText: prompt.promptText,
        errorMessage: null,
      });
    };

    utterance.onerror = () => {
      if (callGeneration !== generation) return;
      deps.onStateChange({
        status: 'error',
        source: 'speech-synthesis',
        promptText: prompt.promptText,
        errorMessage: 'Browser speech playback failed.',
      });
    };

    deps.onStateChange({
      status: 'loading',
      source: 'speech-synthesis',
      promptText: prompt.promptText,
      errorMessage: null,
    });
    synth.speak(utterance);
  };

  const play = (prompt: VoiceAudioPrompt) => {
    generation += 1;
    const callGeneration = generation;
    stopActiveMedia();

    if (prompt.audioPath && deps.createAudio) {
      deps.onStateChange({
        status: 'loading',
        source: 'native-audio',
        promptText: prompt.promptText,
        errorMessage: null,
      });

      const audio = deps.createAudio(prompt.audioPath);
      activeAudio = audio;
      let fellBack = false;

      const handleAudioFailure = () => {
        if (fellBack || callGeneration !== generation) return;
        fellBack = true;
        if (activeAudio === audio) {
          activeAudio = null;
        }
        speakFallback(prompt, callGeneration);
      };

      audio.onplay = () => {
        if (callGeneration !== generation) return;
        deps.onStateChange({
          status: 'playing',
          source: 'native-audio',
          promptText: prompt.promptText,
          errorMessage: null,
        });
      };

      audio.onended = () => {
        if (callGeneration !== generation) return;
        if (activeAudio === audio) {
          activeAudio = null;
        }
        deps.onStateChange({
          status: 'ended',
          source: 'native-audio',
          promptText: prompt.promptText,
          errorMessage: null,
        });
      };

      audio.onerror = handleAudioFailure;

      try {
        const playResult = audio.play();
        if (playResult && typeof (playResult as Promise<void>).catch === 'function') {
          void (playResult as Promise<void>).catch(handleAudioFailure);
        }
      } catch {
        handleAudioFailure();
      }
      return;
    }

    speakFallback(prompt, callGeneration);
  };

  const stop = () => {
    generation += 1;
    stopActiveMedia();
    deps.onStateChange(INITIAL_VOICE_STATE);
  };

  return {
    play,
    stop,
    getGeneration: () => generation,
  };
}
