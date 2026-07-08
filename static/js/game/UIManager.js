import { GameState } from './GameState.js';
import { togglePause } from './GameController.js';

export function setupUI(scene) {
    // Add Grid Lines
    let gridGraphics = scene.add.graphics({ lineStyle: { width: 1, color: 0x1f422e, alpha: 0.5 } });
    for(let i=0; i<900; i+=50) gridGraphics.strokeLineShape(new Phaser.Geom.Line(i, 0, i, 850));
    for(let j=0; j<850; j+=50) gridGraphics.strokeLineShape(new Phaser.Geom.Line(0, j, 900, j));

    // Top UI Panels - Multi-layered for premium feel and no overlap
    scene.add.rectangle(400, 40, 800, 80, 0x0b1a13).setOrigin(0.5).setAlpha(0.9); // Main top bar
    scene.add.rectangle(400, 140, 780, 120, 0x12291d).setOrigin(0.5).setAlpha(0.85); // Question panel
    
    scene.scoreText = scene.add.text(20, 20, 'SCORE: 0', { fontSize: '22px', fill: '#10b981', fontFamily: 'Outfit', fontWeight: '800' });
    scene.livesText = scene.add.text(680, 20, 'LIVES: ' + GameState.lives, { fontSize: '22px', fill: '#fbbf24', fontFamily: 'Outfit', fontWeight: '800' }).setOrigin(1, 0);
    
    scene.questionText = scene.add.text(400, 140, 'Loading mission...', { 
        fontSize: '22px', 
        fill: '#f8fafc', 
        fontFamily: 'Outfit',
        align: 'center',
        wordWrap: { width: 740 }
    }).setOrigin(0.5);

    scene.feedbackText = scene.add.text(400, 500, '', {
        fontSize: '38px',
        fill: '#fff',
        fontFamily: 'Outfit',
        fontWeight: '900',
        stroke: '#000',
        strokeThickness: 8
    }).setOrigin(0.5).setAlpha(0);

    // Pause overlay text (hidden by default)
    scene.pauseOverlay = scene.add.text(400, 600, 'PAUSED', {
        fontSize: '64px',
        fill: '#fbbf24',
        fontFamily: 'Outfit',
        fontWeight: '900',
        stroke: '#000',
        strokeThickness: 10
    }).setOrigin(0.5).setAlpha(0).setDepth(100);

    // --- In-Game Navigation Controls ---
    let leftBtnBg = scene.add.circle(70, 1130, 45, 0x10b981, 0.3).setStrokeStyle(3, 0x10b981).setInteractive({ useHandCursor: true });
    scene.add.text(70, 1130, '⬅️', { fontSize: '38px' }).setOrigin(0.5);

    let rightBtnBg = scene.add.circle(730, 1130, 45, 0x10b981, 0.3).setStrokeStyle(3, 0x10b981).setInteractive({ useHandCursor: true });
    scene.add.text(730, 1130, '➡️', { fontSize: '38px' }).setOrigin(0.5);

    let pauseBtnBg = scene.add.circle(400, 1130, 45, 0x10b981, 0.3).setStrokeStyle(3, 0x10b981).setInteractive({ useHandCursor: true });
    window.gamePauseIcon = scene.add.text(400, 1130, '⏸️', { fontSize: '38px' }).setOrigin(0.5);

    leftBtnBg.on('pointerdown', () => { GameState.isLeftPressed = true; });
    leftBtnBg.on('pointerup', () => { GameState.isLeftPressed = false; });
    leftBtnBg.on('pointerout', () => { GameState.isLeftPressed = false; });

    rightBtnBg.on('pointerdown', () => { GameState.isRightPressed = true; });
    rightBtnBg.on('pointerup', () => { GameState.isRightPressed = false; });
    rightBtnBg.on('pointerout', () => { GameState.isRightPressed = false; });

    pauseBtnBg.on('pointerdown', () => { if (!GameState.gameOver) togglePause(scene); });
}

export function showFeedback(scene, msg, color) {
    scene.feedbackText.setText(msg);
    scene.feedbackText.setColor(color === 0x10b981 ? '#10b981' : '#ef4444');
    scene.tweens.add({
        targets: scene.feedbackText,
        alpha: 1,
        duration: 300,
        yoyo: true,
        hold: 1400
    });
}
