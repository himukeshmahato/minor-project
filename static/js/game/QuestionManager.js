import { GameState } from './GameState.js';
import { endGame } from './GameController.js';

export function loadNextQuestion(scene) {
    GameState.isTransitioning = false;
    
    if (GameState.lives <= 0 || GameState.currentIndex >= GameState.questions.length) {
        endGame(scene);
        return;
    }

    let qData = GameState.questions[GameState.currentIndex];
    scene.questionText.setText(`Q${GameState.currentIndex+1}: ${qData.question}`);
    
    // Dynamic question font size based on length to prevent vertical panels overlap
    let qFontSize = '22px';
    if (qData.question.length > 120) {
        qFontSize = '16px';
    } else if (qData.question.length > 80) {
        qFontSize = '18px';
    } else if (qData.question.length > 50) {
        qFontSize = '20px';
    }
    scene.questionText.setFontSize(qFontSize);
    
    // BACKGROUND RE-FETCH: If we are near the end of available questions but haven't reached the user's requested limit
    let requestedLimit = window.QUESTION_COUNT || 10;
    if (GameState.questions.length < requestedLimit && GameState.currentIndex >= GameState.questions.length - 2) {
        fetch(`/quiz/game/api/questions/${GameState.pdfId}/?limit=${requestedLimit}`)
            .then(res => res.json())
            .then(data => {
                data.questions.forEach(newQ => {
                    if (!GameState.questions.find(q => q.id === newQ.id)) {
                        GameState.questions.push(newQ);
                        console.log("DEBUG: New question found and added in background.");
                    }
                });
            });
    }
    
    // Cleanup previous options
    GameState.fallingOptions.forEach(op => {
        if(op) {
            op.destroy();
            if(op.textObj) op.textObj.destroy();
        }
    });
    GameState.fallingOptions = [];

    // Spawn 4 options (Centered spacing for 800px wide canvas to prevent cutoffs)
    let xPositions = [100, 300, 500, 700];
    Phaser.Utils.Array.Shuffle(xPositions);
    
    let optionsList = [
        {k: 'A', text: qData.options.A},
        {k: 'B', text: qData.options.B},
        {k: 'C', text: qData.options.C},
        {k: 'D', text: qData.options.D}
    ];

    optionsList.forEach((opt, idx) => {
        // Start falling from BELOW the question panel (top 200px to be safe)
        let block = scene.add.sprite(xPositions[idx], 220 + (Math.random() * 60), 'option_block');
        block.speed = (0.5 + Math.random() * 0.5); // Removed multiplier here, applied in update
        block.optionKey = opt.k;
        
        // Dynamic option text size based on length to prevent text overflow from blocks
        let optFontSize = '16px';
        let wordWrapWidth = 160;
        if (opt.text.length > 65) {
            optFontSize = '12px';
            wordWrapWidth = 170;
        } else if (opt.text.length > 40) {
            optFontSize = '13px';
            wordWrapWidth = 165;
        } else if (opt.text.length > 25) {
            optFontSize = '14px';
        }
        
        let txt = scene.add.text(xPositions[idx], block.y, `${opt.k}. ${opt.text}`, {
            fontSize: optFontSize,
            fill: '#f8fafc',
            fontFamily: 'Outfit',
            align: 'center',
            wordWrap: { width: wordWrapWidth }
        }).setOrigin(0.5);

        block.textObj = txt;
        GameState.fallingOptions.push(block);
    });
}
