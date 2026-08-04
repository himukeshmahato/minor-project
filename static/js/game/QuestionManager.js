/**
 * @file QuestionManager.js
 * @description Manages MCQ question loading, text sizing, and spawning of falling answer blocks with variable physics speeds.
 */
import { GameState } from './GameState.js';
import { endGame } from './GameController.js';
import { Sound } from './SoundEngine.js';

// ─────────────────────────────────────────────────────────────────────────────
// 1. DYNAMIC QUESTION & OPTION BLOCK SPAWNER
// Spawns 4 option blocks with random Y offsets, text wrapping, speech synthesis TTS, and dynamic question fetching
// ─────────────────────────────────────────────────────────────────────────────
const SPAWN_Y_MIN = 250;

export function loadNextQuestion(scene) {
    GameState.isTransitioning = false;
    Sound.playNewQuestion();

    if (GameState.lives <= 0 || GameState.currentIndex >= GameState.questions.length) {
        endGame(scene);
        return;
    }

    const qData = GameState.questions[GameState.currentIndex];
    scene.questionText.setText(`Q${GameState.currentIndex + 1}: ${qData.question}`);

    // Dynamic font size based on question length
    let qFontSize = '32px';
    if      (qData.question.length > 140) qFontSize = '22px';
    else if (qData.question.length > 110) qFontSize = '24px';
    else if (qData.question.length > 80)  qFontSize = '26px';
    else if (qData.question.length > 50)  qFontSize = '28px';
    scene.questionText.setFontSize(qFontSize);

    // Read the question aloud using Web Speech API
    if (window.speechSynthesis) {
        window.speechSynthesis.cancel(); // Stop any current speech
        
        // Store globally to prevent garbage collection stopping the audio mid-sentence
        window.currentUtterance = new SpeechSynthesisUtterance(qData.question);
        window.currentUtterance.rate = 1.0;
        window.currentUtterance.pitch = 1.0;
        
        // Wait a tiny bit for the browser to register the cancel before speaking
        setTimeout(() => {
            window.speechSynthesis.speak(window.currentUtterance);
        }, 50);
    }

    // Background re-fetch when nearing end of loaded questions
    const requestedLimit = window.QUESTION_COUNT || 10;
    if (
        GameState.questions.length < requestedLimit &&
        GameState.currentIndex >= GameState.questions.length - 2
    ) {
        fetch(`/game/api/questions/${GameState.pdfId}/?limit=${requestedLimit}`)
            .then(r => r.json())
            .then(data => {
                data.questions.forEach(newQ => {
                    if (!GameState.questions.find(q => q.id === newQ.id)) {
                        GameState.questions.push(newQ);
                    }
                });
            })
            .catch(() => {});
    }

    // Destroy previous option blocks
    GameState.fallingOptions.forEach(op => {
        if (op) {
            op.destroy();
            if (op.textObj) op.textObj.destroy();
        }
    });
    GameState.fallingOptions = [];

    // Evenly spread 4 option blocks across canvas width
    // Margins: 100px on each side → spread across 600px ÷ 3 gaps = 200px each
    const xPositions = [100, 300, 500, 700];
    Phaser.Utils.Array.Shuffle(xPositions);

    const optionsList = [
        { k: 'A', text: qData.options ? (qData.options.A || qData.options.a || '') : '' },
        { k: 'B', text: qData.options ? (qData.options.B || qData.options.b || '') : '' },
        { k: 'C', text: qData.options ? (qData.options.C || qData.options.c || '') : '' },
        { k: 'D', text: qData.options ? (qData.options.D || qData.options.d || '') : '' },
    ];

    optionsList.forEach((opt, idx) => {
        const startY = SPAWN_Y_MIN + Math.random() * 60;
        const block  = scene.add.sprite(xPositions[idx], startY, `option_block_${opt.k}`);
        block.speed    = 0.5 + Math.random() * 0.5;
        block.optionKey = opt.k;

        const textStr = String(opt.text || '');
        // Dynamic text size for better readability
        let optFontSize  = '24px';
        let wrapWidth    = 175;
        if      (textStr.length > 70) { optFontSize = '15px'; wrapWidth = 180; }
        else if (textStr.length > 50) { optFontSize = '17px'; wrapWidth = 180; }
        else if (textStr.length > 35) { optFontSize = '19px'; wrapWidth = 175; }
        else if (textStr.length > 20) { optFontSize = '21px'; wrapWidth = 175; }

        const txt = scene.add.text(xPositions[idx], block.y, `${opt.k}. ${textStr}`, {
            fontSize:  optFontSize,
            fill:      '#ffffff',
            fontFamily: 'Outfit',
            fontWeight: '700',
            align:     'center',
            wordWrap:  { width: wrapWidth },
            shadow: { color: '#000000', fill: true, offsetX: 1, offsetY: 1, blur: 4 }
        }).setOrigin(0.5);

        block.textObj = txt;
        GameState.fallingOptions.push(block);
    });
}
