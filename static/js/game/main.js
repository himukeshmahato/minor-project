import { GameState } from './GameState.js';
import GameScene from './GameScene.js';

// Fetch questions first after user clicks Start
window.initPhaserGame = function() {
    let container = document.getElementById('game-container');
    GameState.pdfId = container ? container.dataset.pdfid : null;

    if (window.gameInstance) {
        window.gameInstance.destroy(true);
    }

    // CAPTURE LOBBY SETTINGS
    GameState.lives = window.GAME_LIVES || 3;
    GameState.gameSpeedMultiplier = window.GAME_SPEED || 1;
    let limit = window.QUESTION_COUNT || 10;
    
    // Reset game state for fresh start
    GameState.reset();

    fetch(`/quiz/game/api/questions/${GameState.pdfId}/?limit=${limit}`)
        .then(response => response.json())
        .then(data => {
            GameState.questions = data.questions;
            if(GameState.questions.length > 0) {
                // Config for Phaser
                const config = {
                    type: Phaser.AUTO,
                    scale: {
                        mode: Phaser.Scale.FIT,
                        autoCenter: Phaser.Scale.CENTER_BOTH,
                        width: 800,
                        height: 1200 // More vertical for mobile-first feel
                    },
                    parent: 'game-container',
                    backgroundColor: '#0b1a13',
                    physics: {
                        default: 'arcade',
                        arcade: { debug: false }
                    },
                    scene: GameScene
                };
                
                window.gameInstance = new Phaser.Game(config);
            } else {
                if (container) {
                    container.innerHTML = "<h3 style='color:red;'>No questions were generated!</h3>";
                }
            }
        });
};
