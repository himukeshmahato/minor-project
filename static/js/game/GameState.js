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

    // Reset state when game restarts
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

