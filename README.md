# 🤖 SMB Chatbot — AI Customer Service for Small Businesses

A local AI chatbot system for small businesses (cafes, plumbers, salons, dental offices, etc.) that handles customer queries, booking, and FAQs — so you never miss a lead at odd hours.

**Offline-capable. Privacy-first. Easy to customize.**

## ✨ Features

- **Smart Chat Engine** — Intent recognition with fuzzy matching, handles typos and natural language
- **Booking System** — Customers can view and book available appointment slots
- **Admin Panel** — View conversations, manage FAQs, handle booking slots
- **Embeddable Widget** — Drop into any website with a single `<script>` tag
- **Notifications** — Email (SMTP) + SMS (Twilio) + Webhooks when customers chat or book
- **Fully Customizable** — Colors, branding, business info, training data
- **Offline-Ready** — Runs entirely on your machine, no cloud dependency

## 🚀 Quick Start

### 1. Clone & Install

```bash
git clone https://github.com/gummyclawbot-debug/smb-chatbot.git
cd smb-chatbot
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure

```bash
cp .env.example .env
# Edit .env with your business details
```

### 3. Run

```bash
python run.py
```

Visit:
- **Chat Widget**: http://localhost:5000
- **Admin Panel**: http://localhost:5000/admin (default: admin/changeme)

## 📁 Project Structure

```
smb-chatbot/
├── app/                    # Flask backend
│   ├── server.py           # API routes + admin panel
│   ├── static/             # CSS, JS, images
│   │   ├── css/widget.css
│   │   └── js/
│   │       ├── chat.js     # Chat widget logic
│   │       └── embed.js    # Embeddable script loader
│   └── templates/          # Jinja2 HTML templates
│       ├── widget.html     # Chat widget page
│       ├── admin.html      # Admin dashboard
│       ├── faq.html        # FAQ management
│       ├── login.html      # Admin login
│       └── slots.html      # Booking slot management
├── chatbot/                # Core chatbot engine
│   ├── engine.py           # Intent matching, sessions, booking
│   └── notifications.py    # Email, SMS, webhook hooks
├── training_data/          # Business training data (JSON)
│   ├── cafe.json           # Sample: café business
│   └── plumber.json        # Sample: plumber business
├── scripts/
│   └── train.py            # Training data validator + CSV importer
├── tests/
│   └── test_engine.py      # Unit tests
├── run.py                  # Entry point
├── requirements.txt
├── .env.example
└── README.md
```

## 🎨 Embedding the Widget

Add this to any website:

```html
<script src="https://your-server.com/embed.js"></script>
```

Or for custom API endpoint:

```html
<script>window.SMB_CHAT_API = 'https://your-server.com';</script>
<script src="https://your-server.com/embed.js"></script>
```

## 🏋️ Training & Customization

### Training Data Format (JSON)

```json
{
  "business": {
    "name": "My Business",
    "phone": "+1234567890",
    "hours": "Mon-Fri 9-5"
  },
  "intents": [
    {
      "tag": "greeting",
      "patterns": ["hi", "hello", "hey"],
      "responses": ["Welcome to {business_name}!"]
    }
  ],
  "faq": [
    {
      "question": "Do you deliver?",
      "answer": "Yes, we deliver within 5 miles!"
    }
  ]
}
```

### Import from CSV

```bash
python scripts/train.py --csv my_faqs.csv
# CSV format: question,answer columns
```

### Validate Training Data

```bash
python scripts/train.py
```

### Available Placeholders

Use these in responses — they auto-fill from your config:

| Placeholder | Source |
|-------------|--------|
| `{business_name}` | BUSINESS_NAME env var or training data |
| `{phone}` | BUSINESS_PHONE |
| `{email}` | BUSINESS_EMAIL |
| `{address}` | BUSINESS_ADDRESS |
| `{hours}` | BUSINESS_HOURS |

## ⚙️ Configuration Reference

All settings go in `.env`:

| Variable | Description | Default |
|----------|-------------|---------|
| `FLASK_PORT` | Server port | 5000 |
| `FLASK_SECRET_KEY` | Session encryption key | (required) |
| `BUSINESS_NAME` | Your business name | My Business |
| `BUSINESS_TYPE` | Business type | cafe |
| `BUSINESS_HOURS` | Operating hours | — |
| `ADMIN_USERNAME` | Admin login | admin |
| `ADMIN_PASSWORD` | Admin password | changeme |
| `WIDGET_PRIMARY_COLOR` | Widget theme color | #2563eb |
| `WIDGET_HEADER_TEXT` | Chat header text | Chat with us! |
| `SMTP_HOST` | Email server | — |
| `TWILIO_ACCOUNT_SID` | Twilio SID for SMS | — |
| `WEBHOOK_URL` | Webhook endpoint | — |

## 🚢 Deployment

### Local Desktop (Recommended for Privacy)

```bash
python run.py
# Runs on http://localhost:5000
```

### Production (Gunicorn)

```bash
gunicorn -w 4 -b 0.0.0.0:5000 app.server:app
```

### Docker

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY . .
RUN pip install -r requirements.txt
EXPOSE 5000
CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "app.server:app"]
```

## 🧪 Testing

```bash
python -m pytest tests/ -v
# or
python tests/test_engine.py
```

## 📄 License

MIT
