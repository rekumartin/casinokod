from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import datetime
from typing import Callable

from flask import Flask, flash, redirect, render_template, request, session, url_for

app = Flask(__name__)
app.secret_key = "change-me-in-production"
STARTING_BALANCE = 2000
DAILY_BONUS = 250


@dataclass
class RoundResult:
    game: str
    bet: int
    payout: int
    message: str


def current_balance() -> int:
    if "balance" not in session:
        session["balance"] = STARTING_BALANCE
    return int(session["balance"])


def game_history() -> list[dict]:
    history = session.get("history")
    if not isinstance(history, list):
        session["history"] = []
    return session["history"]


def record_result(result: RoundResult) -> None:
    history = game_history()
    history.insert(
        0,
        {
            "time": datetime.now().strftime("%H:%M:%S"),
            "game": result.game,
            "bet": result.bet,
            "payout": result.payout,
            "message": result.message,
        },
    )
    session["history"] = history[:15]


def update_balance(delta: int) -> None:
    session["balance"] = current_balance() + delta


def parse_bet(raw_bet: str) -> int:
    try:
        bet = int(raw_bet)
    except (TypeError, ValueError):
        return 0
    return max(bet, 0)


def slot_spin() -> tuple[list[str], bool]:
    symbols = ["🍒", "🍋", "🔔", "💎", "7️⃣", "👑", "🍀"]
    reel = [random.choice(symbols) for _ in range(3)]
    return reel, len(set(reel)) == 1


def play_slots(bet: int) -> RoundResult:
    reel, jackpot = slot_spin()
    if jackpot:
        payout = bet * 8
        return RoundResult("Slots", bet, payout, f"{' '.join(reel)} — JACKPOT! You win ${payout}.")
    two_match = len(set(reel)) == 2
    if two_match:
        payout = bet // 2
        return RoundResult("Slots", bet, payout, f"{' '.join(reel)} — Two matched. You win ${payout}.")
    return RoundResult("Slots", bet, -bet, f"{' '.join(reel)} — No match. You lose ${bet}.")


def play_roulette(bet: int, color: str, number: int) -> RoundResult:
    wheel_number = random.randint(0, 36)
    wheel_color = "green" if wheel_number == 0 else ("red" if wheel_number % 2 == 0 else "black")

    if number == wheel_number:
        payout = bet * 35
        return RoundResult("Roulette", bet, payout, f"{wheel_number} {wheel_color}: Straight hit! You win ${payout}.")

    if color == wheel_color:
        payout = bet
        return RoundResult("Roulette", bet, payout, f"{wheel_number} {wheel_color}: Color win! You win ${payout}.")

    return RoundResult("Roulette", bet, -bet, f"{wheel_number} {wheel_color}: No luck. You lose ${bet}.")


def draw_card() -> str:
    return random.choice(["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"])


def hand_value(hand: list[str]) -> int:
    total = 0
    aces = 0
    for card in hand:
        if card in {"J", "Q", "K"}:
            total += 10
        elif card == "A":
            total += 11
            aces += 1
        else:
            total += int(card)
    while total > 21 and aces > 0:
        total -= 10
        aces -= 1
    return total


def play_blackjack(bet: int) -> RoundResult:
    player = [draw_card(), draw_card()]
    dealer = [draw_card(), draw_card()]

    while hand_value(player) < 17:
        player.append(draw_card())
    while hand_value(dealer) < 17:
        dealer.append(draw_card())

    p_score, d_score = hand_value(player), hand_value(dealer)
    hand_text = f"You: {player} ({p_score}) | Dealer: {dealer} ({d_score})."

    if p_score > 21:
        return RoundResult("Blackjack", bet, -bet, f"{hand_text} Bust, you lose ${bet}.")
    if d_score > 21 or p_score > d_score:
        payout = int(bet * 1.5) if p_score == 21 else bet
        return RoundResult("Blackjack", bet, payout, f"{hand_text} You win ${payout}.")
    if p_score == d_score:
        return RoundResult("Blackjack", bet, 0, f"{hand_text} Push.")
    return RoundResult("Blackjack", bet, -bet, f"{hand_text} You lose ${bet}.")


def play_dice_duel(bet: int, pick: str) -> RoundResult:
    player_roll, house_roll = random.randint(1, 6), random.randint(1, 6)
    outcome = "high" if player_roll >= 4 else "low"
    text = f"You rolled {player_roll}, house rolled {house_roll}."
    if pick == outcome and player_roll >= house_roll:
        payout = bet
        return RoundResult("Dice Duel", bet, payout, f"{text} Great call! You win ${payout}.")
    return RoundResult("Dice Duel", bet, -bet, f"{text} You lose ${bet}.")


@app.context_processor
def inject_global_data():
    return {
        "balance": current_balance(),
        "history": game_history(),
        "leaderboard": [
            {"name": "LuckyLina", "profit": 12450},
            {"name": "SpinKing", "profit": 9020},
            {"name": "AcePilot", "profit": 7860},
        ],
    }


@app.get("/")
def index():
    result = session.pop("last_result", None)
    return render_template("index.html", result=result)


@app.get("/games")
def games():
    return render_template("games.html")


@app.post("/play/slots")
def slots():
    return handle_game(play_slots)


@app.post("/play/roulette")
def roulette():
    color = request.form.get("color", "red")
    number = parse_bet(request.form.get("number"))

    def run(bet: int) -> RoundResult:
        return play_roulette(bet, color, number)

    return handle_game(run)


@app.post("/play/blackjack")
def blackjack():
    return handle_game(play_blackjack)


@app.post("/play/dice")
def dice():
    pick = request.form.get("pick", "high")

    def run(bet: int) -> RoundResult:
        return play_dice_duel(bet, pick)

    return handle_game(run)


@app.post("/bonus")
def claim_bonus():
    last_claim = session.get("bonus_claimed")
    today = datetime.now().strftime("%Y-%m-%d")
    if last_claim == today:
        flash("Daily bonus already claimed today.")
    else:
        update_balance(DAILY_BONUS)
        session["bonus_claimed"] = today
        flash(f"Daily bonus claimed: +${DAILY_BONUS}!")
    return redirect(url_for("index"))


@app.post("/shop/chips")
def buy_chips():
    package = request.form.get("package", "small")
    packages = {"small": 500, "medium": 1500, "large": 4000}
    amount = packages.get(package, 500)
    update_balance(amount)
    flash(f"Purchased {package.title()} chip pack: +${amount} demo chips.")
    return redirect(url_for("index"))


@app.post("/reset")
def reset_balance():
    session["balance"] = STARTING_BALANCE
    session["history"] = []
    flash(f"Balance reset to ${STARTING_BALANCE}.")
    return redirect(url_for("index"))


def handle_game(game_fn: Callable[[int], RoundResult]):
    bet = parse_bet(request.form.get("bet"))
    if bet <= 0:
        flash("Enter a valid bet greater than 0.")
        return redirect(url_for("games"))
    if bet > current_balance():
        flash("Insufficient balance for that bet.")
        return redirect(url_for("games"))

    result = game_fn(bet)
    update_balance(result.payout)
    record_result(result)
    session["last_result"] = result.__dict__
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)