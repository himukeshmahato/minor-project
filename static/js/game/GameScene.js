/**
 * @file GameScene.js
 * @description Core Phaser Scene class managing player paddle movement, physics collision checks, and game loop updates.
 */
// pyrefly: ignore [missing-import]
import { GameState } from './GameState.js';
// pyrefly: ignore [missing-import]
import { setupUI } from './UIManager.js';
// pyrefly: ignore [missing-import]
import { loadNextQuestion } from './QuestionManager.js';
// pyrefly: ignore [missing-import]
import { handleCollision, handleMissedBlocks } from './CollisionHandler.js';
// pyrefly: ignore [missing-import]
import { togglePause } from './GameController.js';

import { Sound } from './SoundEngine.js';

// Logical canvas dimensions (must match main.js & UIManager.js)
const CW = 800;
const CH = 1200;
const PLAYER_Y = CH - 175;  // Player sits above the control bar (1025px)
const MISS_Y   = CH - 140;  // Block "missed" threshold (below player, above buttons)

export default class GameScene extends Phaser.Scene {
    constructor() {
        super({ key: 'GameScene' });
    }

    // ─────────────────────────────────────────────────────────────────────────────
    // 1. PROCEDURAL GRAPHICS PRELOADER
    // Generates player paddle and 4 distinct colored option block textures in memory
    // ─────────────────────────────────────────────────────────────────────────────
    preload() {
        // Generate procedural textures — no external asset files needed
        const g = this.add.graphics();

        // Player basket
        g.fillStyle(0x10b981, 1);
        g.fillRoundedRect(0, 0, 160, 32, 10);
        g.generateTexture('player_basket', 160, 32);
        g.clear();

        // Falling option blocks (4 colors)
        const optionColors = {
            'A': { bg: 0x0f172a, border: 0x3b82f6 }, // Blue
            'B': { bg: 0x052e16, border: 0x10b981 }, // Green
            'C': { bg: 0x431407, border: 0xf97316 }, // Orange
            'D': { bg: 0x2e1065, border: 0xa855f7 }  // Purple
        };

        for (const [key, colors] of Object.entries(optionColors)) {
            g.fillStyle(colors.bg, 1);
            g.lineStyle(2, colors.border, 1);
            g.fillRoundedRect(0, 0, 180, 140, 12);
            g.strokeRoundedRect(0, 0, 180, 140, 12);
            g.generateTexture(`option_block_${key}`, 180, 140);
            g.clear();
        }
        
        g.destroy();
    }

    // ─────────────────────────────────────────────────────────────────────────────
    // 2. SCENE LIFECYCLE INITIALIZER
    // Initializes Web Audio engine, player paddle sprite, keyboard/touch input listeners, and loads initial question
    // ─────────────────────────────────────────────────────────────────────────────
    create() {
        // Initialize Web Audio and start ambient loop
        Sound.init();
        Sound.startGameplayMusic();

        setupUI(this);

        // Player basket — centered at logical canvas width
        this.player = this.physics.add.sprite(CW / 2, PLAYER_Y, 'player_basket');
        this.player.setCollideWorldBounds(true);
        // Make physics world match canvas
        this.physics.world.setBounds(0, 0, CW, CH);

        // Keyboard
        this.cursors = this.input.keyboard.createCursorKeys();
        this.input.keyboard.on('keydown-SPACE', () => { if (!GameState.gameOver) togglePause(this); });
        this.input.keyboard.on('keydown-P',     () => { if (!GameState.gameOver) togglePause(this); });

        // Close nav dropdown on any canvas touch/click
        this.input.on('pointerdown', () => {
            const dd = document.getElementById('profileDropdown');
            if (dd) dd.classList.remove('show');
        });

        loadNextQuestion(this);
    }

    // ─────────────────────────────────────────────────────────────────────────────
    // 3. CORE GAME LOOP (UPDATE ENGINE)
    // Frame-rate normalised movement, touch drag control, block falling physics, and AABB collision checks
    // ─────────────────────────────────────────────────────────────────────────────
    update(time, delta) {
        if (GameState.gameOver || GameState.gamePaused) return;

        // Frame-rate normalised delta (targets 60 fps)
        const dt = delta / 16.666;
        const SPEED = 480;

        // ── Keyboard movement ──────────────────────────────────────
        if (this.cursors.left.isDown || GameState.isLeftPressed) {
            this.player.setVelocityX(-SPEED * dt);
        } else if (this.cursors.right.isDown || GameState.isRightPressed) {
            this.player.setVelocityX(SPEED * dt);
        } else {
            this.player.setVelocityX(0);
        }

        // ── Touch drag-to-move — only if NOT hitting a control button ───
        if (this.input.activePointer.isDown) {
            const px = this.input.activePointer.x;
            // Guard: ignore taps on the bottom control strip (y > MISS_Y)
            if (this.input.activePointer.y < MISS_Y) {
                if (px < this.player.x - 20) {
                    this.player.setVelocityX(-SPEED * dt);
                } else if (px > this.player.x + 20) {
                    this.player.setVelocityX(SPEED * dt);
                }
            }
        }

        // ── Move falling blocks ────────────────────────────────────
        GameState.fallingOptions.forEach(op => {
            if (!op.active) return;
            op.y += op.speed * (window.GAME_SPEED || 1) * dt;
            op.textObj.y = op.y;

            // ─────────────────────────────────────────────────────────────
            // Axis-Aligned Bounding Box (AABB) Collision Detection Algorithm
            // Checks bounding rectangle overlap between player paddle and falling block
            // ─────────────────────────────────────────────────────────────
            if (Phaser.Geom.Intersects.RectangleToRectangle(
                this.player.getBounds(), op.getBounds()
            )) {
                handleCollision(op.optionKey, this);
            }

            // Block fell past player
            if (op.y > MISS_Y) {
                op.active = false;
                op.setVisible(false);
                op.textObj.setVisible(false);
            }
        });

        handleMissedBlocks(this);
    }
}
