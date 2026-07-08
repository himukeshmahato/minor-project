import { GameState } from './GameState.js';
import { setupUI } from './UIManager.js';
import { loadNextQuestion } from './QuestionManager.js';
import { handleCollision, handleMissedBlocks } from './CollisionHandler.js';
import { togglePause } from './GameController.js';

export default class GameScene extends Phaser.Scene {
    constructor() {
        super({ key: 'GameScene' });
    }

    preload() {
        // Generate dummy textures so we don't need external assets
        let graphics = this.add.graphics();
        
        // Player basket (emerald color)
        graphics.fillStyle(0x10b981, 1);
        graphics.fillRoundedRect(0, 0, 140, 30, 8);
        graphics.generateTexture('player_basket', 140, 30);
        graphics.clear();
        
        // Falling block (surface color)
        graphics.fillStyle(0x12291d, 1);
        graphics.lineStyle(2, 0x1f422e, 1);
        graphics.fillRoundedRect(0, 0, 180, 130, 10);
        graphics.strokeRoundedRect(0, 0, 180, 130, 10);
        graphics.generateTexture('option_block', 180, 130);
        graphics.destroy();
    }

    create() {
        // Setup all static UI elements from UIManager
        setupUI(this);
        
        // Player (centered at 400)
        this.player = this.physics.add.sprite(400, 810, 'player_basket');
        this.player.setCollideWorldBounds(true);
        
        this.cursors = this.input.keyboard.createCursorKeys();
        
        // Keyboard pause toggle (Space or P)
        this.input.keyboard.on('keydown-SPACE', () => { if (!GameState.gameOver) togglePause(this); });
        this.input.keyboard.on('keydown-P', () => { if (!GameState.gameOver) togglePause(this); });

        // Bug Fix: Close profile dropdown when touching the game canvas
        this.input.on('pointerdown', () => {
            const dropdown = document.getElementById('profileDropdown');
            if (dropdown) dropdown.classList.remove('show');
        });

        // Start with first question
        loadNextQuestion(this);
    }

    update(time, delta) {
        if (GameState.gameOver || GameState.gamePaused) return;

        // Normalizing factor for 60fps (16.66ms per frame)
        const dt = delta / 16.666;

        // Movement (Keyboard + Mobile Buttons)
        if (this.cursors.left.isDown || GameState.isLeftPressed) {
            this.player.setVelocityX(-500 * dt);
        } else if (this.cursors.right.isDown || GameState.isRightPressed) {
            this.player.setVelocityX(500 * dt);
        } else {
            this.player.setVelocityX(0);
        }

        // Touch support
        if (this.input.activePointer.isDown) {
            if (this.input.activePointer.x < this.player.x) {
                this.player.setVelocityX(-500 * dt);
            } else {
                this.player.setVelocityX(500 * dt);
            }
        }

        // Move falling objects
        GameState.fallingOptions.forEach(op => {
            if (op.active) {
                // Apply current live speed
                op.y += op.speed * (window.GAME_SPEED || 1) * dt;
                op.textObj.y = op.y;
                
                // Collision Check AABB
                if (Phaser.Geom.Intersects.RectangleToRectangle(this.player.getBounds(), op.getBounds())) {
                    handleCollision(op.optionKey, this);
                }
                
                // Missed option
                if (op.y > 900) {
                    op.active = false;
                    op.setVisible(false);
                    op.textObj.setVisible(false);
                }
            }
        });

        // Check for missed blocks penalty
        handleMissedBlocks(this);
    }
}
