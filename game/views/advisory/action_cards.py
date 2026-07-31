"""
Action Cards Module (`action_cards.py`)

Handles:
- Generation of dynamic, targeted action cards based on performance metrics
"""

def generate_action_cards(weakest, strongest, velocity_metrics, streak, flat_advisories):
    """
    Generates targeted action cards for weakest chapter, improvement velocity,
    learning streak, mastered chapters, and PDF expansion incentives.
    """
    action_cards = []
    velocity_label = velocity_metrics['velocity_label']
    velocity_color = velocity_metrics['velocity_color']
    velocity = velocity_metrics['velocity']
    first_half_avg = velocity_metrics['first_half_avg']
    second_half_avg = velocity_metrics['second_half_avg']

    # Card 1: Weakest chapter focus
    if weakest and weakest['accuracy'] < 80:
        gap = round(80.0 - weakest['accuracy'], 1)
        action_cards.append({
            'icon':    '⚠️',
            'color':   weakest['color'],
            'title':   f"Focus On: {weakest['chapter_name']}",
            'message': (
                f"Lowest accuracy chapter at {weakest['accuracy']}% ({weakest['attempts_count']} attempts). "
                f"Needs +{gap}% to reach 80% mastery. Play a targeted 5-question round now."
            ),
            'link':    f"/game/play/{weakest['pdf_id']}/",
            'cta':     'Start 5-Q Round',
        })

    # Card 2: Velocity / trend
    action_cards.append({
        'icon':    '📈' if velocity > 0 else ('📉' if velocity < 0 else '📊'),
        'color':   velocity_color,
        'title':   'Improvement Velocity',
        'message': (
            f"Comparing earlier sessions ({first_half_avg}%) to recent sessions ({second_half_avg}%): {velocity_label}. "
            + ("Great momentum — keep practicing!" if velocity > 5
               else ("Scores are dropping. Review notes before replaying." if velocity < -5
                     else "Performance is steady. Challenge yourself with more questions."))
        ),
        'link':    None,
        'cta':     None,
    })

    # Card 3: Streak card
    if streak >= 3:
        action_cards.append({
            'icon':    '🔥',
            'color':   '#fb923c',
            'title':   f'{streak}-Day Learning Streak!',
            'message': (
                "Incredible consistency! Daily practice is the fastest way to build "
                "long-term retention. Don't break the chain."
            ),
            'link':    None,
            'cta':     None,
        })
    elif streak == 0:
        action_cards.append({
            'icon':    '📅',
            'color':   '#94a3b8',
            'title':   'Start a Daily Streak',
            'message': (
                "You haven't played today yet. Even one short 5-question game session "
                "a day dramatically improves recall over time."
            ),
            'link':    '/quiz/upload/',
            'cta':     'Play Today',
        })

    # Card 4: Strongest chapter celebration
    if strongest and strongest['accuracy'] >= 80:
        action_cards.append({
            'icon':    '⭐',
            'color':   '#10b981',
            'title':   f"Mastered: {strongest['chapter_name']}",
            'message': (
                f"You scored {strongest['accuracy']}% on average in this chapter. "
                "Your conceptual understanding here is solid — great work!"
            ),
            'link':    f"/game/play/{strongest['pdf_id']}/",
            'cta':     'Challenge Mode',
        })

    # Card 5: Encourage uploading if only 1 chapter
    if len(flat_advisories) == 1:
        action_cards.append({
            'icon':    '📄',
            'color':   '#a78bfa',
            'title':   'Expand Your Knowledge',
            'message': (
                "You've only played one chapter. Upload more PDFs to discover "
                "your performance across different subjects and topics."
            ),
            'link':    '/quiz/upload/',
            'cta':     'Upload PDF',
        })

    return action_cards
