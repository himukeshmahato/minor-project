/**
 * @file CollisionHandler.js
 * @description Handles paddle-block collisions, correct/wrong option validation, sound triggers, and life deduction.
 */
import { GameState } from './GameState.js';
import { showFeedback } from './UIManager.js';
import { loadNextQuestion } from './QuestionManager.js';
import { Sound } from './SoundEngine.js';

// ─────────────────────────────────────────────────────────────────────────────
// 1. PADDLE-OPTION AABB COLLISION RESOLUTION
// Triggered by Axis-Aligned Bounding Box (AABB) overlap between player paddle & option block.
// Validates caught answer block against correct option, updates score/lives, and logs attempt
// ─────────────────────────────────────────────────────────────────────────────

export function handleCollision(selectedKey, scene) {
    if (GameState.isTransitioning) return;
    GameState.isTransitioning = true;
    
    // Immediately disable all blocks from colliding again to prevent double triggers
    GameState.fallingOptions.forEach(op => { 
        op.active = false; 
        if (op.optionKey === selectedKey) {
            op.setTint(0xfbbf24); // Highlight the caught option
        } else {
            op.setVisible(false);
            op.textObj.setVisible(false);
        }
    });
    
    let qData = GameState.questions[GameState.currentIndex];
    
    // Normalize comparison to prevent issues with whitespace or case
    const normalizedSelected = String(selectedKey).trim().toUpperCase();
    const normalizedCorrect = String(qData.correct_answer).trim().toUpperCase();
    
    // Satisfying thunk for catching block
    Sound.playBlockCatch();

    if (normalizedSelected === normalizedCorrect) {
        setTimeout(() => Sound.playCorrect(), 150); // slight delay after catch
        GameState.score += 10;
        scene.scoreText.setText('SCORE: ' + GameState.score);
        showFeedback(scene, `Correct! ${normalizedSelected} was right`, 0x10b981);
    } else {
        setTimeout(() => Sound.playWrong(), 150);
        GameState.lives -= 1;
        if (GameState.lives === 1) setTimeout(() => Sound.playCriticalWarning(), 800);
        scene.livesText.setText('LIVES: ' + GameState.lives);
        showFeedback(scene, `Wrong! You caught ${normalizedSelected}. Correct was ${normalizedCorrect}`, 0xff0000);
    }
    
    GameState.attemptLog.push({
        question_id: qData.id,
        question: qData.question,
        selected: normalizedSelected,
        correct: normalizedCorrect,
        explanation: qData.explanation,
        status: normalizedSelected === normalizedCorrect ? 'Correct' : 'Wrong'
    });

    GameState.currentIndex++;
    setTimeout(() => {
        loadNextQuestion(scene);
    }, 2000); // 2 second pause for feedback
}

// ─────────────────────────────────────────────────────────────────────────────
// 2. MISSED BLOCK TIMEOUT HANDLER
// Detects when all falling option blocks pass below paddle threshold and deducts a life
// ─────────────────────────────────────────────────────────────────────────────

export function handleMissedBlocks(scene) {
    // If all options missed and not game over
    let activeBlocks = GameState.fallingOptions.filter(o => o.active);
    if (activeBlocks.length === 0 && GameState.fallingOptions.length > 0 && !GameState.gameOver && scene.feedbackText.alpha === 0 && !GameState.isTransitioning) {
        Sound.playBlockMiss();
        GameState.isTransitioning = true;
        GameState.lives -= 1;
        if (GameState.lives === 1) setTimeout(() => Sound.playCriticalWarning(), 800);
        scene.livesText.setText('LIVES: ' + GameState.lives);
        showFeedback(scene, "Missed! Correct was " + GameState.questions[GameState.currentIndex].correct_answer, 0xff0000);
        
        GameState.attemptLog.push({
            question_id: GameState.questions[GameState.currentIndex].id,
            question: GameState.questions[GameState.currentIndex].question,
            selected: 'None',
            correct: GameState.questions[GameState.currentIndex].correct_answer,
            explanation: GameState.questions[GameState.currentIndex].explanation,
            status: 'Missed'
        });

        GameState.currentIndex++;
        setTimeout(() => loadNextQuestion(scene), 1500);
    }
}
