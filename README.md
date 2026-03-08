# Royal Neon Casino (Python + HTML)

A fuller online-casino style demo built with Flask templates and custom graphics-style UI.

## Included features
- Main lobby page with hero section and game navigation.
- Multiple games:
  - Mega Slots (2-match and jackpot payouts)
  - European Roulette (color + straight number bet)
  - Blackjack auto-play
  - Dice Duel
- Wallet + transaction history panel.
- Daily bonus claim mechanic.
- Chip shop package purchases.
- Leaderboard panel.
- Responsive dark neon graphics styling.

## Run
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Then open: <http://localhost:5000>

## Notes
- This is a demo casino simulation for local development/learning.
- Uses session storage for wallet/history state.