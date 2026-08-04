/**
 * @file GameState.js
 * @description Centralized reactive data container holding score, lives, current questions, and input state.
 */
// ─────────────────────────────────────────────────────────────────────────────
// 1. GAME SESSION REACTIVE STORE
// Holds score, lives, current questions list, falling options array, and mobile touch state
// ─────────────────────────────────────────────────────────────────────────────
export const GameState = {
    pdfId: null,
    questions: [],
    currentIndex: 0,
    score: 0,
    lives: 3,
    gameOver: false,
    gamePaused: false,
    attemptLog: [],
    gameSpeedMultiplier: 1,
    isTransitioning: false,
    totalQuestions: 0,

    // Scene references and input state
    fallingOptions: [],
    optionKeys: ['A', 'B', 'C', 'D'],
    isLeftPressed: false,
    isRightPressed: false,

    // Resets reactive state on new session initialization
    reset() {
        this.score = 0;
        this.currentIndex = 0;
        this.gameOver = false;
        this.gamePaused = false;
        this.attemptLog = [];
        this.isTransitioning = false;
        this.fallingOptions = [];
        this.isLeftPressed = false;
        this.isRightPressed = false;
        this.totalQuestions = 0;
    }
};

