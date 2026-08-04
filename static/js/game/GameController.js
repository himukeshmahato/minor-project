/**
 * @file GameController.js
 * @description Orchestrates game session lifecycle including pause/resume, session termination, and score submission.
 */
import { GameState } from './GameState.js';
import { Sound } from './SoundEngine.js';

// ─────────────────────────────────────────────────────────────────────────────
// 1. GAME PAUSE & RESUME CONTROLLER
// Toggles global game pause state, sound engine audio state, and UI overlay visibility
// ─────────────────────────────────────────────────────────────────────────────
export function togglePause(scene) {
    GameState.gamePaused = !GameState.gamePaused;
    if (GameState.gamePaused) {
        Sound.playPause();
        Sound.pauseMusic();
        if (window.gamePauseIcon) { window.gamePauseIcon.setText('▶️'); }
        if (scene.pauseOverlay) scene.pauseOverlay.setAlpha(0.8);
    } else {
        Sound.playResume();
        Sound.resumeMusic();
        if (window.gamePauseIcon) { window.gamePauseIcon.setText('⏸️'); }
        if (scene.pauseOverlay) scene.pauseOverlay.setAlpha(0);
    }
}

// ─────────────────────────────────────────────────────────────────────────────
// 2. GAME SESSION TERMINATION & RESULTS SUBMISSION PIPELINE
// Calculates final accuracy, cleans up canvas assets, and posts score metrics to Django backend
// ─────────────────────────────────────────────────────────────────────────────
export function endGame(scene) {
    if (window.speechSynthesis) window.speechSynthesis.cancel();
    Sound.stopGameplayMusic();
    Sound.playGameOver();
    GameState.gameOver = true;
    scene.questionText.setText("Game Over!");

    let attemptLog = GameState.attemptLog || [];
    let correctCount = attemptLog.length > 0
        ? attemptLog.filter(a => a.status === 'Correct').length
        : Math.floor(GameState.score / 10);

    let totalQ = attemptLog.length > 0
        ? attemptLog.length
        : Math.max(1, GameState.totalQuestions || GameState.questions.length || 1, correctCount);

    let wrongCount = Math.max(0, totalQ - correctCount);
    let rawAccuracy = totalQ > 0 ? (correctCount / totalQ) * 100 : 0;
    let accuracy = Math.min(100, Math.max(0, Math.round(rawAccuracy)));

    GameState.fallingOptions.forEach(op => {
        if(op) {op.destroy(); op.textObj.destroy();}
    });

    // Show results directly on the game canvas
    scene.add.rectangle(400, 600, 620, 360, 0x0b1a13, 0.95).setOrigin(0.5);
    scene.add.text(400, 460, 'Game Over!', {
        fontSize: '36px', fill: '#fbbf24', fontFamily: 'Outfit', fontWeight: '900'
    }).setOrigin(0.5);
    scene.add.text(400, 525, `Score: ${GameState.score}  |  Correct: ${correctCount}/${totalQ}  |  Accuracy: ${accuracy}%`, {
        fontSize: '18px', fill: '#f8fafc', fontFamily: 'Outfit', align: 'center', wordWrap: { width: 580 }
    }).setOrigin(0.5);
    scene.add.text(400, 585, 'Saving results...', {
        fontSize: '15px', fill: '#94a3b8', fontFamily: 'Outfit', align: 'center'
    }).setOrigin(0.5);

    // Hide mobile controls on Game Over
    const mobileControls = document.querySelector('.mobile-controls');
    if (mobileControls) mobileControls.style.setProperty('display', 'none', 'important');

    // Submit score to backend then redirect to result page
    const scoreData = {
        pdf_id: GameState.pdfId,
        total_questions: totalQ,
        correct_answers: correctCount,
        wrong_answers: wrongCount,
        score: GameState.score,
        accuracy: accuracy,
        attempt_log: GameState.attemptLog || []
    };

    fetch('/game/api/submit_score/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(scoreData)
    })
    .then(res => res.json())
    .then(data => {
        if (data.status === 'success') {
            setTimeout(() => {
                document.body.classList.remove('distraction-free');
                // Always exit fullscreen cleanly before navigating away
                localStorage.setItem('qf_fullscreen', 'false');
                const exitFs = document.fullscreenElement
                    ? document.exitFullscreen()
                    : Promise.resolve();
                exitFs.catch(() => {}).finally(() => {
                    window.location.href = `/game/result/${data.attempt_id}/`;
                });
            }, 1500);
        } else {
            throw new Error('Score save failed');
        }
    })
    .catch(() => {
        // Fallback: show button to go back if submission failed
        setTimeout(() => {
            let btnBg = scene.add.rectangle(400, 680, 240, 50, 0x10b981).setOrigin(0.5).setInteractive({ useHandCursor: true });
            scene.add.text(400, 680, 'Upload Another PDF', {
                fontSize: '18px', fill: '#fff', fontFamily: 'Outfit', fontWeight: 'bold'
            }).setOrigin(0.5);
            btnBg.on('pointerdown', () => {
                document.body.classList.remove('distraction-free');
                localStorage.setItem('qf_fullscreen', 'false');
                const exitFs = document.fullscreenElement
                    ? document.exitFullscreen()
                    : Promise.resolve();
                exitFs.catch(() => {}).finally(() => {
                    window.location.href = '/quiz/upload/';
                });
            });
        }, 500);
    });
}
