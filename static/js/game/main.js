/**
 * @file main.js
 * @description Main entry point for initializing the Phaser game canvas, loading MCQs from the API, and configuring game settings.
 */
// pyrefly: ignore [missing-import]
import { GameState } from './GameState.js';
// pyrefly: ignore [missing-import]
import GameScene from './GameScene.js';

// Detect mobile for layout adjustments
const isMobile = /Android|iPhone|iPad|iPod|Opera Mini|IEMobile/i.test(navigator.userAgent)
    || (window.innerWidth <= 768);

// Responsive canvas dimensions
// We use a fixed logical canvas of 800×1200 (portrait) and let Phaser's
// FIT + CENTER_BOTH scale it to fill the container on any screen size.
const CANVAS_W = 800;
const CANVAS_H = 1200;

// ─────────────────────────────────────────────────────────────────────────────
// 1. PHASER GAME BOOTSTRAPPER & API LOADER
// Fetches questions for PDF ID, configures Phaser canvas scaling, multi-touch input, and initializes GameScene
// ─────────────────────────────────────────────────────────────────────────────
window.initPhaserGame = function () {
    const container = document.getElementById('game-container');
    GameState.pdfId = container ? container.dataset.pdfid : null;

    if (window.gameInstance) {
        window.gameInstance.destroy(true);
        window.gameInstance = null;
    }

    // Capture lobby settings
    GameState.lives = window.GAME_LIVES || 3;
    GameState.gameSpeedMultiplier = window.GAME_SPEED || 1;
    const limit = window.QUESTION_COUNT || 10;

    // Reset for fresh start
    GameState.reset();
    GameState.lives = window.GAME_LIVES || 3;
    GameState.gameSpeedMultiplier = window.GAME_SPEED || 1;

    fetch(`/game/api/questions/${GameState.pdfId}/?limit=${limit}`)
        .then(response => response.json())
        .then(data => {
            GameState.questions = data.questions;
            GameState.totalQuestions = data.questions.length;

            if (GameState.questions.length > 0) {
                const config = {
                    type: Phaser.AUTO,
                    scale: {
                        mode: Phaser.Scale.FIT,
                        autoCenter: Phaser.Scale.CENTER_BOTH,
                        width: CANVAS_W,
                        height: CANVAS_H,
                        // Expand to fill full parent container
                        parent: 'game-container',
                    },
                    parent: 'game-container',
                    backgroundColor: '#0b1a13',
                    physics: {
                        default: 'arcade',
                        arcade: { debug: false }
                    },
                    // Disable context menu on long-press (mobile)
                    disableContextMenu: true,
                    // Enable multi-touch
                    input: {
                        touch: {
                            capture: true,
                        }
                    },
                    scene: GameScene
                };

                window.gameInstance = new Phaser.Game(config);
            } else {
                if (container) {
                    container.innerHTML = `
                        <div style="display:flex;align-items:center;justify-content:center;height:100%;flex-direction:column;gap:1rem;padding:2rem;text-align:center;">
                            <span style="font-size:3rem;">😕</span>
                            <h3 style="color:#ef4444;margin:0;">No questions generated yet!</h3>
                            <p style="color:#94a3b8;margin:0;">The AI may still be generating questions. Wait 10 seconds and refresh.</p>
                        </div>`;
                }
            }
        })
        .catch(err => {
            console.error('Failed to load questions:', err);
            if (container) {
                container.innerHTML = `<div style="display:flex;align-items:center;justify-content:center;height:100%;flex-direction:column;gap:1rem;padding:2rem;text-align:center;"><span style="font-size:3rem;">❌</span><h3 style="color:#ef4444;margin:0;">Connection error. Please refresh.</h3></div>`;
            }
        });
};
