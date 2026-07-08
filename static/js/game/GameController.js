import { GameState } from './GameState.js';

export function togglePause(scene) {
    GameState.gamePaused = !GameState.gamePaused;
    if (GameState.gamePaused) {
        if (window.gamePauseIcon) { window.gamePauseIcon.setText('▶️'); }
        if (scene.pauseOverlay) scene.pauseOverlay.setAlpha(0.8);
    } else {
        if (window.gamePauseIcon) { window.gamePauseIcon.setText('⏸️'); }
        if (scene.pauseOverlay) scene.pauseOverlay.setAlpha(0);
    }
}

export function endGame(scene) {
    GameState.gameOver = true;
    scene.questionText.setText("Game Over!");
    
    let correctCount = GameState.score / 10;
    let totalQ = GameState.questions.length || 1;
    let accuracy = Math.round((correctCount / totalQ) * 100);
    
    GameState.fallingOptions.forEach(op => {
        if(op) {op.destroy(); op.textObj.destroy();}
    });

    // Show results directly on the game canvas.
    scene.add.rectangle(400, 600, 600, 340, 0x0b1a13, 0.95).setOrigin(0.5);
    scene.add.text(400, 470, 'Game Over!', {
        fontSize: '36px', fill: '#fbbf24', fontFamily: 'Outfit', fontWeight: '900'
    }).setOrigin(0.5);
    scene.add.text(400, 535, `Score: ${GameState.score}  |  Correct: ${correctCount}/${totalQ}  |  Accuracy: ${accuracy}%`, {
        fontSize: '20px', fill: '#f8fafc', fontFamily: 'Outfit', align: 'center', wordWrap: { width: 560 }
    }).setOrigin(0.5);
    scene.add.text(400, 600, 'Score saving & dashboard will be\nadded in Part 3!', {
        fontSize: '17px', fill: '#94a3b8', fontFamily: 'Outfit', align: 'center', lineSpacing: 6
    }).setOrigin(0.5);

    // Hide mobile controls on Game Over
    const mobileControls = document.querySelector('.mobile-controls');
    if (mobileControls) mobileControls.style.setProperty('display', 'none', 'important');

    // Back button inside Phaser
    setTimeout(() => {
        let btnBg = scene.add.rectangle(400, 680, 240, 50, 0x10b981).setOrigin(0.5).setInteractive({ useHandCursor: true });
        let btnText = scene.add.text(400, 680, 'Upload Another PDF', {
            fontSize: '18px', fill: '#fff', fontFamily: 'Outfit', fontWeight: 'bold'
        }).setOrigin(0.5);
        
        btnBg.on('pointerdown', () => {
            document.body.classList.remove('distraction-free');
            if(typeof spaNavigate === 'function') {
                spaNavigate('/quiz/upload/');
            } else {
                window.location.href = '/quiz/upload/';
            }
        });
    }, 500);
}
