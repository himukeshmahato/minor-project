/**
 * @file UIManager.js
 * @description Constructs in-game HUD displays, score/lives banners, bottom touch controls, and pause menu overlays.
 */
// pyrefly: ignore [missing-import]
import { GameState } from './GameState.js';
// pyrefly: ignore [missing-import]
import { togglePause } from './GameController.js';

// Canvas logical dimensions (must match main.js)
const CW = 800;   // canvas width
const CH = 1200;  // canvas height

// Bottom control bar Y position — well within canvas, above the fold
const CTRL_Y = CH - 80;   // 1120px — 80px from bottom
const CTRL_R = 55;         // button radius (larger tap target for mobile)

// ─────────────────────────────────────────────────────────────────────────────
// 1. IN-GAME HUD & TOUCH CONTROL BUILDER
// Renders top HUD score/lives panel, question banner, center feedback text, and bottom mobile touch buttons
// ─────────────────────────────────────────────────────────────────────────────
export function setupUI(scene) {
    // ── Background grid ────────────────────────────────────────────
    const grid = scene.add.graphics({ lineStyle: { width: 1, color: 0x1f422e, alpha: 0.4 } });
    for (let x = 0; x < CW; x += 60) grid.strokeLineShape(new Phaser.Geom.Line(x, 0, x, CH));
    for (let y = 0; y < CH; y += 60) grid.strokeLineShape(new Phaser.Geom.Line(0, y, CW, y));

    // ── Top HUD bar ────────────────────────────────────────────────
    scene.add.rectangle(CW / 2, 40, CW, 80, 0x0b1a13).setOrigin(0.5).setAlpha(0.95);

    // Score & Lives — left and right of top bar
    scene.scoreText = scene.add.text(18, 18, 'SCORE: 0', {
        fontSize: '24px', fill: '#10b981', fontFamily: 'Outfit', fontWeight: '800'
    });
    scene.livesText = scene.add.text(CW - 18, 18, 'LIVES: ' + GameState.lives, {
        fontSize: '24px', fill: '#fbbf24', fontFamily: 'Outfit', fontWeight: '800'
    }).setOrigin(1, 0);

    // ── Question panel ─────────────────────────────────────────────
    scene.add.rectangle(CW / 2, 155, CW - 20, 150, 0x12291d).setOrigin(0.5).setAlpha(0.9);
    scene.add.rectangle(CW / 2, 155, CW - 20, 150, 0x000000, 0).setOrigin(0.5)
        .setStrokeStyle(1, 0x1f422e);

    scene.questionText = scene.add.text(CW / 2, 155, 'Loading mission...', {
        fontSize: '32px',
        fill: '#bef264',
        fontFamily: 'Outfit',
        fontWeight: '700',
        align: 'center',
        wordWrap: { width: CW - 60 },
        shadow: { color: '#000000', fill: true, offsetX: 1, offsetY: 1, blur: 3 }
    }).setOrigin(0.5);

    // ── Feedback text (center-ish, above player zone) ───────────────
    scene.feedbackText = scene.add.text(CW / 2, 780, '', {
        fontSize: '34px',
        fill: '#fff',
        fontFamily: 'Outfit',
        fontWeight: '900',
        stroke: '#000',
        strokeThickness: 7,
        wordWrap: { width: CW - 40 },
        align: 'center'
    }).setOrigin(0.5).setAlpha(0);

    // ── Pause overlay ──────────────────────────────────────────────
    scene.pauseOverlay = scene.add.text(CW / 2, CH / 2, 'PAUSED', {
        fontSize: '72px',
        fill: '#fbbf24',
        fontFamily: 'Outfit',
        fontWeight: '900',
        stroke: '#000',
        strokeThickness: 10
    }).setOrigin(0.5).setAlpha(0).setDepth(100);

    // ── Bottom control bar background ──────────────────────────────
    scene.add.rectangle(CW / 2, CTRL_Y, CW, 130, 0x0b1a13, 0.85).setOrigin(0.5);
    scene.add.rectangle(CW / 2, CTRL_Y - 65, CW, 2, 0x1f422e, 0.6).setOrigin(0.5);

    // ── LEFT button ────────────────────────────────────────────────
    const leftBg = scene.add.rectangle(80, CTRL_Y, 120, 90, 0x10b981, 0.25)
        .setStrokeStyle(3, 0x10b981)
        .setInteractive({ useHandCursor: true });
    scene.add.text(80, CTRL_Y, '◀', {
        fontSize: '36px', fill: '#10b981', fontFamily: 'Outfit', fontWeight: '900'
    }).setOrigin(0.5);

    // ── PAUSE button (center) ──────────────────────────────────────
    const pauseBg = scene.add.rectangle(CW / 2, CTRL_Y, 120, 90, 0xfbbf24, 0.2)
        .setStrokeStyle(3, 0xfbbf24)
        .setInteractive({ useHandCursor: true });
    window.gamePauseIcon = scene.add.text(CW / 2, CTRL_Y, '⏸', {
        fontSize: '34px', fill: '#fbbf24', fontFamily: 'Outfit', fontWeight: '900'
    }).setOrigin(0.5);

    // ── RIGHT button ───────────────────────────────────────────────
    const rightBg = scene.add.rectangle(CW - 80, CTRL_Y, 120, 90, 0x10b981, 0.25)
        .setStrokeStyle(3, 0x10b981)
        .setInteractive({ useHandCursor: true });
    scene.add.text(CW - 80, CTRL_Y, '▶', {
        fontSize: '36px', fill: '#10b981', fontFamily: 'Outfit', fontWeight: '900'
    }).setOrigin(0.5);

    // ── Pointer events ─────────────────────────────────────────────
    leftBg.on('pointerdown', () => { GameState.isLeftPressed = true; });
    leftBg.on('pointerup', () => { GameState.isLeftPressed = false; });
    leftBg.on('pointerout', () => { GameState.isLeftPressed = false; });
    leftBg.on('pointercancel', () => { GameState.isLeftPressed = false; });

    rightBg.on('pointerdown', () => { GameState.isRightPressed = true; });
    rightBg.on('pointerup', () => { GameState.isRightPressed = false; });
    rightBg.on('pointerout', () => { GameState.isRightPressed = false; });
    rightBg.on('pointercancel', () => { GameState.isRightPressed = false; });

    pauseBg.on('pointerdown', () => { if (!GameState.gameOver) togglePause(scene); });

    // Close nav dropdown when touching game canvas
    scene.input.on('pointerdown', () => {
        const dd = document.getElementById('profileDropdown');
        if (dd) dd.classList.remove('show');
    });
}

// ─────────────────────────────────────────────────────────────────────────────
// 2. DYNAMIC CANVAS FEEDBACK ANIMATOR
// Animates temporary glowing text feedback for correct/wrong answer catch events using Phaser Tweens
// ─────────────────────────────────────────────────────────────────────────────
export function showFeedback(scene, msg, color) {
    scene.feedbackText.setText(msg);
    scene.feedbackText.setColor(color === 0x10b981 ? '#10b981' : '#ef4444');
    scene.tweens.add({
        targets: scene.feedbackText,
        alpha: 1,
        duration: 280,
        yoyo: true,
        hold: 1400
    });
}
