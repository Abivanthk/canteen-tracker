from flask import Flask, render_template, jsonify, request
from flask_socketio import SocketIO, emit
import asyncio
from telegram import Bot
from telegram.error import TelegramError

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'
socketio = SocketIO(app, cors_allowed_origins="*")

# Telegram Bot Configuration
TELEGRAM_BOT_TOKEN = "8412634459:AAEGRcIegSLe1YdPGyrNBhk1cd1sI1hd7pw"
TELEGRAM_CHAT_ID = -1003310155447

# Seat configuration - True means vacant (green), False means occupied (red)
# Outer tables (1-17): 8 seats each
# Inner tables (18-29): 4 seats each
seats = {
    # Outer tables - 8 seats each (horizontal: 1-3, 14-17)
    1: [True] * 8,
    2: [True] * 8,
    3: [True] * 8,
    4: [True] * 8,
    5: [True] * 8,
    6: [True] * 8,
    7: [True] * 8,
    8: [True] * 8,
    9: [True] * 8,
    10: [True] * 8,
    11: [True] * 8,
    12: [True] * 8,
    13: [True] * 8,
    14: [True] * 8,
    15: [True] * 8,
    16: [True] * 8,
    17: [True] * 8,

    # Inner tables - 4 seats each (vertical: 18-29)
    18: [True] * 4,
    19: [True] * 4,
    20: [True] * 4,
    21: [True] * 4,
    22: [True] * 4,
    23: [True] * 4,
    24: [True] * 4,
    25: [True] * 4,
    26: [True] * 4,
    27: [True] * 4,
    28: [True] * 4,
    29: [True] * 4,
}


def count_vacant_seats():
    """Count total vacant seats"""
    total = 0
    for table_seats in seats.values():
        total += sum(table_seats)
    return total


def get_total_seats():
    """Get total number of seats"""
    total = 0
    for table_seats in seats.values():
        total += len(table_seats)
    return total


async def send_telegram_notification(message):
    """Send notification to Telegram group"""
    try:
        bot = Bot(token=TELEGRAM_BOT_TOKEN)
        await bot.send_message(chat_id=TELEGRAM_CHAT_ID, text=message)
        return True
    except TelegramError as e:
        print(f"Telegram error: {e}")
        return False


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/student')
def student_view():
    return render_template('student_view.html')


@app.route('/api/seats', methods=['GET'])
def get_seats():
    """Get current seat status"""
    return jsonify({
        'seats': seats,
        'vacant_count': count_vacant_seats(),
        'total_seats': get_total_seats()
    })


@socketio.on('connect')
def handle_connect():
    """Handle client connection"""
    print('Client connected')
    emit('seat_update', {
        'seats': seats,
        'vacant_count': count_vacant_seats(),
        'total_seats': get_total_seats()
    })


@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection"""
    print('Client disconnected')


@socketio.on('toggle_seat')
def handle_toggle_seat(data):
    """Toggle seat status and broadcast to all clients"""
    table = data.get('table')
    seat_index = data.get('seat_index')

    if table in seats and 0 <= seat_index < len(seats[table]):
        # Toggle seat status
        seats[table][seat_index] = not seats[table][seat_index]
        vacant_count = count_vacant_seats()
        total_seats = get_total_seats()

        # Prepare notification message
        status = "vacant" if seats[table][seat_index] else "occupied"
        message = f"🪑 Canteen Seat Update!\n\n"
        message += f"📍 Table {table}, Seat {seat_index + 1}: Now {status.upper()}\n"
        message += f"✅ Vacant seats: {vacant_count}/{total_seats}\n"
        message += f"❌ Occupied seats: {total_seats - vacant_count}/{total_seats}\n\n"

        if vacant_count > 0:
            message += f"🟢 Seats Available!"
        else:
            message += f"🔴 All Seats Occupied!"

        # Send Telegram notification asynchronously
        try:
            asyncio.run(send_telegram_notification(message))
        except Exception as e:
            print(f"Error sending notification: {e}")

        # Broadcast to all connected clients in real-time
        emit('seat_update', {
            'seats': seats,
            'vacant_count': vacant_count,
            'total_seats': total_seats,
            'updated_table': table,
            'updated_seat': seat_index
        }, broadcast=True)


if __name__ == '__main__':
    socketio.run(app, debug=True, port=5000, allow_unsafe_werkzeug=True)