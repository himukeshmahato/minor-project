/**
 * @file SoundEngine.js
 * @description Web Audio API synthesis engine for decoding base64 WAV buffers, crossfading background music, and triggering SFX.
 */
import { AudioData } from './audio_data.js';

// ─────────────────────────────────────────────────────────────────────────────
// 1. WEB AUDIO API SYNTHESIS ENGINE
// Decodes base64 WAV buffers, handles gain node routing, SFX playback, and music loops
// ─────────────────────────────────────────────────────────────────────────────
export class SoundEngine {
    constructor() {
        this.ctx = null;
        this.masterGain = null;
        this.buffers = {};
        this.initialized = false;
        this.muted = false;
        this.bgSource = null;
    }

    // ─────────────────────────────────────────────────────────────────────────────
    // 2. AUDIO CONTEXT INITIALIZATION & BASE64 WAV DECODER
    // Decodes embedded base64 Data URIs into Web Audio API AudioBuffers
    // ─────────────────────────────────────────────────────────────────────────────
    init() {
        if (this.initialized) return;
        try {
            this.ctx = new (window.AudioContext || window.webkitAudioContext)();
            this.masterGain = this.ctx.createGain();
            this.masterGain.gain.value = 0.7;
            this.masterGain.connect(this.ctx.destination);
            
            // Decode all base64 sounds
            this._decode('correct', AudioData.correct);
            this._decode('wrong', AudioData.wrong);
            this._decode('catch', AudioData.catch);
            this._decode('miss', AudioData.miss);
            this._decode('warning', AudioData.warning);
            this._decode('gameover', AudioData.gameover);
            this._decode('ui', AudioData.ui);
            this._decode('bg', AudioData.bg);
            this._decode('lobby', AudioData.lobby);

            this.initialized = true;
        } catch (e) {
            console.warn('SoundEngine: Web Audio API not available', e);
        }
    }

    _decode(key, dataUri) {
        if (!dataUri) return;
        fetch(dataUri)
            .then(res => res.arrayBuffer())
            .then(buffer => this.ctx.decodeAudioData(buffer))
            .then(audioBuffer => {
                this.buffers[key] = audioBuffer;
            })
            .catch(err => console.error("Error decoding audio", key, err));
    }

    // ─────────────────────────────────────────────────────────────────────────────
    // 3. LOW-LEVEL AUDIO BUFFER PLAYBACK ENGINE
    // Creates BufferSourceNode & GainNode instances connected to master output
    // ─────────────────────────────────────────────────────────────────────────────
    _ensure() {
        if (!this.initialized) this.init();
        if (!this.ctx || this.muted) return false;
        if (this.ctx.state === 'suspended') this.ctx.resume();
        return true;
    }

    _play(key, vol = 1.0, loop = false) {
        if (!this._ensure() || !this.buffers[key]) return null;
        
        const src = this.ctx.createBufferSource();
        src.buffer = this.buffers[key];
        src.loop = loop;
        
        const gain = this.ctx.createGain();
        gain.gain.value = vol;
        
        src.connect(gain);
        gain.connect(this.masterGain);
        src.start(0);
        return { src, gain };
    }

    // ─────────────────────────────────────────────────────────────────────────────
    // 4. BACKGROUND MUSIC & CROSSFADE CONTROLLER
    // Handles linear gain ramps, smooth track transitions, and pause/resume fading
    // ─────────────────────────────────────────────────────────────────────────────
    startLobbyMusic() {
        this._crossfade('lobby', 0.8);
    }

    startGameplayMusic() {
        this._crossfade('bg', 0.7);
    }

    _crossfade(key, vol, fadeTime = 1.0) {
        if (!this._ensure()) return;
        
        if (!this.buffers[key]) {
            // Buffer hasn't finished async decoding yet, try again shortly
            setTimeout(() => this._crossfade(key, vol, fadeTime), 100);
            return;
        }
        
        // Stop current track with a fade out
        if (this.bgSource) {
            const oldSource = this.bgSource;
            const gain = oldSource.gain;
            const t = this.ctx.currentTime;
            gain.gain.setValueAtTime(gain.gain.value, t);
            gain.gain.linearRampToValueAtTime(0, t + fadeTime);
            setTimeout(() => {
                if (oldSource.src) {
                    oldSource.src.stop();
                }
            }, fadeTime * 1000);
        }

        // Start new track
        this.bgSource = this._play(key, 0, true);
        if (this.bgSource) {
            const t = this.ctx.currentTime;
            this.bgSource.gain.gain.setValueAtTime(0, t);
            this.bgSource.gain.gain.linearRampToValueAtTime(vol, t + fadeTime);
        }
    }

    stopGameplayMusic(fadeTime = 1.5) {
        if (!this.bgSource) return;
        const gain = this.bgSource.gain;
        const t = this.ctx.currentTime;
        gain.gain.setValueAtTime(gain.gain.value, t);
        gain.gain.linearRampToValueAtTime(0, t + fadeTime);
        const oldSource = this.bgSource;
        this.bgSource = null;
        setTimeout(() => {
            if (oldSource.src) {
                oldSource.src.stop();
            }
        }, fadeTime * 1000);
    }

    pauseMusic() {
        if (!this.bgSource) return;
        this.bgSource.gain.gain.linearRampToValueAtTime(0, this.ctx.currentTime + 0.3);
    }

    resumeMusic() {
        if (!this.bgSource) return;
        this.bgSource.gain.gain.linearRampToValueAtTime(0.8, this.ctx.currentTime + 0.3);
    }

    // ─────────────────────────────────────────────────────────────────────────────
    // 5. GAMEPLAY SOUND EFFECTS (SFX) TRIGGERS
    // Convenience helper methods for catch, miss, correct, wrong, and UI sound effects
    // ─────────────────────────────────────────────────────────────────────────────
    playCorrect() { this._play('correct', 0.8); }
    playWrong() { this._play('wrong', 0.8); }
    playBlockCatch() { this._play('catch', 0.7); }
    playBlockMiss() { this._play('miss', 0.7); }
    playCriticalWarning() { this._play('warning', 0.6); }
    playGameOver() { this._play('gameover', 0.9); }
    playVictory() { this._play('correct', 0.9); } // Fallback to correct
    playPause() { this._play('ui', 0.5); }
    playResume() { this._play('ui', 0.5); }
    playNewQuestion() { this._play('ui', 0.4); }
    playStreak() { this._play('correct', 0.8); }
    playLobbyIntro() { this._play('ui', 0.6); }

    // ─────────────────────────────────────────────────────────────────────────────
    // 6. MASTER VOLUME & MUTE CONTROLS
    // Adjusts master gain node level or mutes all audio streams
    // ─────────────────────────────────────────────────────────────────────────────
    setMasterVolume(v) { if (this.masterGain) this.masterGain.gain.value = Math.max(0, Math.min(1, v)); }
    mute()   { this.muted = true;  if (this.masterGain) this.masterGain.gain.value = 0; }
    unmute() { this.muted = false; if (this.masterGain) this.masterGain.gain.value = 0.7; }
}

export const Sound = new SoundEngine();
window.Sound = Sound;
