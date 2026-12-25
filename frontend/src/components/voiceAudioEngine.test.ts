import { describe, it } from 'node:test';
import assert from 'node:assert/strict';

import {
  createVoicePlaybackController,
  resolveIntentAudioPath,
  resolveVoicePrompt,
  VOICE_AUDIO_MANIFEST,
  type AudioLike,
  type SpeechSynthesisLike,
  type SpeechUtteranceLike,
  type VoicePlaybackState,
} from './voiceAudioEngine';

function createMockAudio() {
  const instance: AudioLike & { paused: boolean; src?: string } = {
    paused: false,
    currentTime: 0,
    onplay: null,
    onended: null,
    onerror: null,
    play: () => Promise.resolve(),
    pause: () => {
      instance.paused = true;
    },
  };
  return instance;
}

function createMockSpeech() {
  let cancelCount = 0;
  let lastUtterance: SpeechUtteranceLike | null = null;
  const synth: SpeechSynthesisLike = {
    cancel: () => {
      cancelCount += 1;
    },
    speak: (utterance) => {
      lastUtterance = utterance;
    },
  };
  const createUtterance = (text: string): SpeechUtteranceLike => ({
    text,
    rate: 1,
    pitch: 1,
    onstart: null,
    onend: null,
    onerror: null,
  });

  return {
    synth,
    createUtterance,
    getCancelCount: () => cancelCount,
    getLastUtterance: () => lastUtterance,
  };
}

describe('voiceAudioEngine (PR 8)', () => {
  it('1. plays native audio source through loading -> playing -> ended states', () => {
    const states: VoicePlaybackState[] = [];
    const mockAudio = createMockAudio();
    const controller = createVoicePlaybackController({
      createAudio: () => mockAudio,
      onStateChange: (state) => states.push(state),
    });

    controller.play({
      id: 'approved-clip',
      audioPath: '/audio/approved.mp3',
      promptText: 'Approved prompt',
      assetStatus: 'ready',
    });

    assert.equal(states.at(-1)?.status, 'loading');
    assert.equal(states.at(-1)?.source, 'native-audio');

    mockAudio.onplay?.();
    assert.equal(states.at(-1)?.status, 'playing');

    mockAudio.onended?.();
    assert.equal(states.at(-1)?.status, 'ended');
  });

  it('2. falls back to Web Speech API when audioPath is null (assets pending)', () => {
    const states: VoicePlaybackState[] = [];
    const speech = createMockSpeech();
    const controller = createVoicePlaybackController({
      createAudio: () => createMockAudio(),
      getSpeechSynthesis: () => speech.synth,
      createUtterance: speech.createUtterance,
      onStateChange: (state) => states.push(state),
    });

    assert.equal(VOICE_AUDIO_MANIFEST.welcome.audioPath, null);
    controller.play(resolveVoicePrompt('welcome'));

    assert.equal(states.at(-1)?.status, 'loading');
    assert.equal(states.at(-1)?.source, 'speech-synthesis');

    speech.getLastUtterance()?.onstart?.();
    assert.equal(states.at(-1)?.status, 'playing');

    speech.getLastUtterance()?.onend?.();
    assert.equal(states.at(-1)?.status, 'ended');
  });

  it('3. falls back to Web Speech API when native audio playback fails', async () => {
    const states: VoicePlaybackState[] = [];
    const mockAudio = createMockAudio();
    mockAudio.play = () => Promise.reject(new Error('404 Not Found'));
    const speech = createMockSpeech();

    const controller = createVoicePlaybackController({
      createAudio: () => mockAudio,
      getSpeechSynthesis: () => speech.synth,
      createUtterance: speech.createUtterance,
      onStateChange: (state) => states.push(state),
    });

    controller.play({
      id: 'missing-clip',
      audioPath: '/audio/missing.mp3',
      promptText: 'Fallback text',
      assetStatus: 'ready',
    });

    await new Promise((resolve) => setTimeout(resolve, 0));

    assert.equal(states.at(-1)?.source, 'speech-synthesis');
    assert.equal(states.at(-1)?.promptText, 'Fallback text');
  });

  it('4. cancels active audio and speech synthesis on stop() (END pressed)', () => {
    const states: VoicePlaybackState[] = [];
    const mockAudio = createMockAudio();
    const speech = createMockSpeech();
    const controller = createVoicePlaybackController({
      createAudio: () => mockAudio,
      getSpeechSynthesis: () => speech.synth,
      createUtterance: speech.createUtterance,
      onStateChange: (state) => states.push(state),
    });

    controller.play({
      id: 'clip-1',
      audioPath: '/audio/clip-1.mp3',
      promptText: 'Prompt 1',
      assetStatus: 'ready',
    });
    mockAudio.onplay?.();

    controller.stop();

    assert.equal(mockAudio.paused, true);
    assert.ok(speech.getCancelCount() >= 1);
    assert.equal(states.at(-1)?.status, 'idle');
    assert.equal(states.at(-1)?.source, 'none');
  });

  it('5. isolates newer calls from stale playback callbacks of an earlier call', () => {
    const states: VoicePlaybackState[] = [];
    const audio1 = createMockAudio();
    const audio2 = createMockAudio();
    let count = 0;

    const controller = createVoicePlaybackController({
      createAudio: () => (++count === 1 ? audio1 : audio2),
      onStateChange: (state) => states.push(state),
    });

    controller.play({
      id: 'call-1',
      audioPath: '/audio/1.mp3',
      promptText: 'Call 1',
      assetStatus: 'ready',
    });
    const staleOnPlay = audio1.onplay;

    controller.play({
      id: 'call-2',
      audioPath: '/audio/2.mp3',
      promptText: 'Call 2',
      assetStatus: 'ready',
    });
    audio2.onplay?.();

    // Stale callback from call 1 must not overwrite call 2 state
    staleOnPlay?.();
    assert.equal(states.at(-1)?.promptText, 'Call 2');
    assert.equal(states.at(-1)?.status, 'playing');
  });

  it('6. reports an error state when browser speech synthesis is unsupported', () => {
    const states: VoicePlaybackState[] = [];
    const controller = createVoicePlaybackController({
      getSpeechSynthesis: () => null,
      onStateChange: (state) => states.push(state),
    });

    controller.play(resolveVoicePrompt('welcome'));

    assert.equal(states.at(-1)?.status, 'error');
    assert.equal(states.at(-1)?.errorMessage, 'Speech playback is not available in this browser.');
  });

  it('7. reports an error state when speech synthesis utterance errors', () => {
    const states: VoicePlaybackState[] = [];
    const speech = createMockSpeech();
    const controller = createVoicePlaybackController({
      getSpeechSynthesis: () => speech.synth,
      createUtterance: speech.createUtterance,
      onStateChange: (state) => states.push(state),
    });

    controller.play(resolveVoicePrompt('1'));
    speech.getLastUtterance()?.onerror?.();

    assert.equal(states.at(-1)?.status, 'error');
    assert.equal(states.at(-1)?.errorMessage, 'Browser speech playback failed.');
  });

  it('8. formats {intent_id}_{lang}.mp3 paths and skips Web Speech for pcm and ha prompts', () => {
    assert.equal(resolveIntentAudioPath('bvas_accreditation_2026', 'ha'), '/audio/bvas_accreditation_2026_ha.mp3');
    const states: VoicePlaybackState[] = [];
    const speech = createMockSpeech();
    const controller = createVoicePlaybackController({
      getSpeechSynthesis: () => speech.synth,
      createUtterance: speech.createUtterance,
      onStateChange: (state) => states.push(state),
    });

    controller.play({
      id: 'bvas-ha',
      audioPath: null,
      promptText: 'A karkashin Dokar Zabe ta 2026...',
      assetStatus: 'pending-asset',
      language: 'ha',
    });

    assert.equal(speech.getLastUtterance(), null);
    assert.equal(states.at(-1)?.status, 'ended');
    assert.equal(states.at(-1)?.source, 'none');
    assert.equal(states.at(-1)?.promptText, 'A karkashin Dokar Zabe ta 2026...');
  });
});
